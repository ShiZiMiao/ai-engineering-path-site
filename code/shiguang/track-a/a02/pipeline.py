"""A2 工程化 RAG 流水线：解析清洗 → 切分 → SQLite 索引 → 混合检索 → 重排 → 回答。

L1/L2 默认且唯一跑通的是 Python 标准库 `sqlite3` 存储（FTS5 可用则用于稀疏候选，
不可用时同口径回退）；sqlite-vec/Chroma 是 L3 适配层；生产路线（SQLAlchemy +
PostgreSQL/pgvector）只在 README 与正文地图。
全部 60 篇 KB 入索引；`KB.split` 只作元数据；评测切分只按 `RQ.split`（dev 20 / test 10）。
"""

from __future__ import annotations

import json
import time
from chunk import STRATEGIES, Chunk, ChunkConfig, chunk_all
from dataclasses import dataclass, field
from pathlib import Path

from answer import Answer, answer_from_context, format_context
from data import KBDocument, RQQuery, load_docs, load_queries
from embed import EmbedConfig, embed_text, load_config
from metrics import (
    RetrievalMetrics,
    evaluate_retrieval,
    slice_by_doc_type,
    summarize,
)
from parse import ParsedDocument, parse_all
from rerank import RerankConfig, rerank
from retrieve import Hit, SearchResult, search
from store import SQLiteStore, adapter_status, fts5_available

CONFIG_PATH = Path(__file__).with_name("config.json")
DEFAULT_DB_PATH = Path(__file__).with_name("data") / "rag.sqlite3"


@dataclass
class Config:
    embed: EmbedConfig
    chunk: ChunkConfig
    top_k: int = 3
    context_max_chars: int = 600
    candidate_n: int = 8
    rrf_k: int = 60
    rerank_enabled: bool = True
    rerank: RerankConfig = field(default_factory=RerankConfig)
    cost_placeholders: dict[str, object] = field(default_factory=dict)


@dataclass
class PipelineResult:
    search: SearchResult
    context_hits: list[Hit]
    context: str
    answer: Answer
    timings_ms: dict[str, float] = field(default_factory=dict)


def load_config_file(path: Path = CONFIG_PATH) -> dict[str, object]:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def load_pipeline_config(path: Path = CONFIG_PATH) -> Config:
    raw = load_config_file(path)
    rerank_raw = raw.get("rerank_weights", {})
    return Config(
        embed=load_config(path),
        chunk=ChunkConfig(
            max_chars=int(raw.get("chunk_max_chars", 120)),
            overlap_chars=int(raw.get("chunk_overlap_chars", 20)),
            min_chars=int(raw.get("min_chunk_chars", 12)),
            strategy=str(raw.get("chunk_strategy", "structure")),
        ),
        top_k=int(raw.get("top_k", 3)),
        context_max_chars=int(raw.get("context_max_chars", 600)),
        candidate_n=int(raw.get("candidate_n", 8)),
        rrf_k=int(raw.get("rrf_k", 60)),
        rerank_enabled=bool(raw.get("rerank_enabled", True)),
        rerank=RerankConfig(
            lexical=float(rerank_raw.get("lexical", 0.5)),
            bm25=float(rerank_raw.get("bm25", 0.3)),
            coverage=float(rerank_raw.get("coverage", 0.2)),
            length_penalty=float(rerank_raw.get("length_penalty", 0.05)),
        ),
        cost_placeholders=dict(raw.get("cost_placeholders", {})),
    )


@dataclass
class BuiltIndex:
    parsed: list[ParsedDocument]
    chunks: list[Chunk]
    store: SQLiteStore
    config: Config
    strategy: str = "structure"
    doc_types: dict[str, str] = field(default_factory=dict)
    timings_ms: dict[str, float] = field(default_factory=dict)


def build_index(
    docs: list[KBDocument],
    config: Config | None = None,
    *,
    db_path: Path | str = DEFAULT_DB_PATH,
    strategy: str | None = None,
    use_fts: bool | None = None,
) -> BuiltIndex:
    """解析→切分→嵌入→写入 SQLite。`strategy` 可覆盖 config 里的切分策略。"""
    config = config or load_pipeline_config()
    chunk_config = config.chunk
    if strategy is not None:
        if strategy not in STRATEGIES:
            raise ValueError(f"未知切分策略：{strategy}（可选 {', '.join(STRATEGIES)}）")
        chunk_config = ChunkConfig(
            max_chars=config.chunk.max_chars,
            overlap_chars=config.chunk.overlap_chars,
            min_chars=config.chunk.min_chars,
            strategy=strategy,
        )
    timings: dict[str, float] = {}
    t0 = time.perf_counter()
    parsed = parse_all(docs)
    timings["parse"] = round((time.perf_counter() - t0) * 1000, 2)
    t0 = time.perf_counter()
    chunks = chunk_all(parsed, chunk_config)
    timings["chunk"] = round((time.perf_counter() - t0) * 1000, 2)
    t0 = time.perf_counter()
    vectors = [embed_text(chunk["text"], config.embed) for chunk in chunks]
    store = SQLiteStore(db_path, use_fts=use_fts)
    store.rebuild(chunks, vectors)
    timings["index"] = round((time.perf_counter() - t0) * 1000, 2)
    return BuiltIndex(
        parsed=parsed,
        chunks=chunks,
        store=store,
        config=config,
        strategy=chunk_config.strategy,
        doc_types={doc["doc_id"]: doc["doc_type"] for doc in docs},
        timings_ms=timings,
    )


def apply_context_budget(hits: list[Hit], max_chars: int) -> list[Hit]:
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


def ask(
    built: BuiltIndex,
    query: str,
    *,
    rerank_enabled: bool | None = None,
    versions: dict[str, str] | None = None,
) -> PipelineResult:
    config = built.config
    timings: dict[str, float] = {}
    t0 = time.perf_counter()
    result = search(
        built.store,
        query,
        embed_config=config.embed,
        candidate_n=config.candidate_n,
        rrf_k=config.rrf_k,
    )
    timings["retrieve"] = round((time.perf_counter() - t0) * 1000, 2)

    use_rerank = config.rerank_enabled if rerank_enabled is None else rerank_enabled
    t0 = time.perf_counter()
    pool = result.pool
    if use_rerank:
        final = rerank(pool, query, config.rerank)[: config.top_k]
    else:
        final = pool[: config.top_k]
    timings["rerank"] = round((time.perf_counter() - t0) * 1000, 2)

    budgeted = apply_context_budget(final, config.context_max_chars)
    context = format_context(budgeted)
    answer = answer_from_context(budgeted, query, versions=versions)
    return PipelineResult(
        search=result,
        context_hits=budgeted,
        context=context,
        answer=answer,
        timings_ms=timings,
    )


def evaluate(
    built: BuiltIndex,
    queries: list[RQQuery],
    split: str = "dev",
    *,
    rerank_enabled: bool | None = None,
) -> dict[str, object]:
    """在指定 split 上跑检索四指标 + A1 并列基线 + 按 doc_type 切片。"""
    if split not in {"dev", "test"}:
        raise ValueError("split 只接受 dev 或 test")
    subset = [query for query in queries if query["split"] == split]
    doc_types = built.doc_types
    k = built.config.top_k
    rows: list[dict[str, object]] = []
    metrics_rows: list[RetrievalMetrics] = []
    for query in subset:
        result = ask(built, query["query"], rerank_enabled=rerank_enabled)
        hits = result.context_hits
        metrics = evaluate_retrieval(hits, query, k)
        metrics_rows.append(metrics)
        rows.append(
            {
                "query_id": query["query_id"],
                "query": query["query"],
                "gold_doc_ids": query["gold_doc_ids"],
                "top_doc_ids": [hit.doc_id for hit in hits],
                "recall_at_k": metrics.recall_at_k,
                "precision_at_k": metrics.precision_at_k,
                "mrr": metrics.mrr,
                "ndcg_at_k": metrics.ndcg_at_k,
                "a1_recall_at_k": metrics.a1_recall_at_k,
            }
        )
    slices: dict[str, dict[str, float]] = {}
    for key, slice_queries in sorted(slice_by_doc_type(subset, doc_types).items()):
        slice_metrics = [
            evaluate_retrieval(
                ask(built, query["query"], rerank_enabled=rerank_enabled).context_hits,
                query,
                k,
            )
            for query in slice_queries
        ]
        summary = summarize(slice_metrics)
        slices[key] = {**summary, "queries": len(slice_queries)}  # type: ignore[dict-item]
    return {
        "split": split,
        "queries": len(subset),
        "top_k": k,
        "strategy": built.strategy,
        "summary": summarize(metrics_rows),
        "slices": slices,
        "rows": rows,
    }


# 评测与观测辅助：切片按 gold 文档的 doc_type 只读派生，不新增标注。


def store_status(store: SQLiteStore) -> dict[str, object]:
    from store import sqlite_version

    return {
        "sqlite_version": sqlite_version(),
        "fts5_available": fts5_available(),
        "using_fts5": store.fts_active,
        "chunks": store.chunk_count(),
        "adapters": adapter_status(),
    }


def load_all() -> tuple[list[KBDocument], list[RQQuery]]:
    return load_docs(), load_queries()
