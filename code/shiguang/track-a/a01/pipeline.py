"""A1 最小闭环：文档→解析→切分→嵌入→检索→拼上下文→回答。

全部 60 篇 KB 入索引；KB.split 只作元数据，不作索引过滤。
评测切分只按 RQ.split（dev 20 / test 10）：dev 调参，test 只评一次。
"""

from __future__ import annotations

import json
from chunk import Chunk, ChunkConfig, chunk_all
from dataclasses import dataclass
from pathlib import Path

from answer import Answer, answer_from_context, format_context
from data import KBDocument, RQQuery, load_docs, load_queries
from embed import EmbedConfig, load_config
from parse import ParsedDocument, parse_all
from retrieve import Hit, Index, build_index, evaluate, search

CONFIG_PATH = Path(__file__).with_name("config.json")


@dataclass
class Config:
    embed: EmbedConfig
    chunk: ChunkConfig
    top_k: int
    context_max_chars: int = 600


@dataclass
class PipelineResult:
    hits: list[Hit]
    context: str
    answer: Answer


def load_pipeline_config(path: Path = CONFIG_PATH) -> Config:
    raw = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    embed = load_config(path)
    chunk = ChunkConfig(max_chars=int(raw.get("chunk_max_chars", 120)))
    top_k = int(raw.get("top_k", 3))
    context_max_chars = int(raw.get("context_max_chars", 600))
    return Config(
        embed=embed,
        chunk=chunk,
        top_k=top_k,
        context_max_chars=context_max_chars,
    )


@dataclass
class RagIndex:
    parsed: list[ParsedDocument]
    chunks: list[Chunk]
    index: Index
    config: Config


def build_rag_index(
    docs: list[KBDocument],
    config: Config | None = None,
    *,
    parsed: list[ParsedDocument] | None = None,
    chunks: list[Chunk] | None = None,
) -> RagIndex:
    config = config or load_pipeline_config()
    parsed_docs = parsed if parsed is not None else parse_all(docs)
    chunk_list = chunks if chunks is not None else chunk_all(parsed_docs, config.chunk)
    index = build_index(chunk_list, config.embed)
    return RagIndex(parsed=parsed_docs, chunks=chunk_list, index=index, config=config)


def apply_context_budget(hits: list[Hit], max_chars: int) -> list[Hit]:
    """按字符预算保留前若干条命中；预算 > 0 时至少保留第一条命中。"""
    if max_chars <= 0:
        return []
    selected: list[Hit] = []
    used = 0
    for hit in hits:
        size = len(hit.chunk_id) + len(hit.text) + 3
        if selected and used + size > max_chars:
            break
        selected.append(hit)
        used += size
    return selected


def ask(index: RagIndex, query: str) -> PipelineResult:
    hits = search(index.index, query, top_k=index.config.top_k)
    budgeted = apply_context_budget(hits, index.config.context_max_chars)
    context = format_context(budgeted)
    answer = answer_from_context(budgeted, query)
    return PipelineResult(hits=hits, context=context, answer=answer)


def run_eval(index: RagIndex, queries: list[RQQuery], split: str = "dev") -> dict[str, object]:
    if split not in {"dev", "test"}:
        raise ValueError("split 只接受 dev 或 test")
    subset = [query for query in queries if query["split"] == split]
    return evaluate(index.index, subset, top_k=index.config.top_k)


def load_all() -> tuple[list[KBDocument], list[RQQuery]]:
    return load_docs(), load_queries()
