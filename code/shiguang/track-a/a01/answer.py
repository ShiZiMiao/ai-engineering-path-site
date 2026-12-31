"""抽取式回答教学桩：只从命中片段取答句，并带 doc_id 引用。

它不是 LLM：按问题字符 n-gram 与句子字面重合选答句，只从检索返回的上下文取句。
默认只取 1 句（max_sentences=1），跳过 `问：` 行，不生成新句子；
上下文为空或没有字面重合时不作答。
真实 LLM 只放 L3 选做并标“未验证”，不用于 L1/L2 验收。
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from embed import tokenize
from retrieve import Hit

_SENTENCE_SPLIT = re.compile(r"(?<=[。！？；\n])")
_REF = re.compile(r"\[(KB\d{4})#c(\d{2})\]")


@dataclass(frozen=True)
class Answer:
    text: str
    citations: list[str]
    used_context: bool


def _sentences(text: str) -> list[str]:
    pieces = [piece.strip() for piece in _SENTENCE_SPLIT.split(text) if piece.strip()]
    return pieces or [text.strip()]


def _gram_set(text: str) -> set[str]:
    tokens = tokenize(text)
    grams: set[str] = set(tokens)
    for index in range(0, len(tokens) - 1):
        grams.add("".join(tokens[index : index + 2]))
    return grams


def answer_from_context(context: list[Hit], query: str, max_sentences: int = 1) -> Answer:
    """从上下文的命中文档片段里选与问题字面重合最高的答句，附引用。

    跳过 `问：` 行；默认只取 1 句；没有字面重合时不作答。
    """
    if not context:
        return Answer(text="上下文为空：无法回答，请检查检索。", citations=[], used_context=False)

    query_grams = _gram_set(query)
    candidates: list[tuple[int, str, str]] = []
    for hit in context:
        doc_id = hit.doc_id
        chunk_suffix = hit.chunk_id.split("#")[-1]
        for sentence in _sentences(hit.text):
            if sentence.startswith("问："):
                continue
            sentence_grams = _gram_set(sentence)
            overlap = len(query_grams & sentence_grams)
            candidates.append((overlap, sentence, f"[{doc_id}#{chunk_suffix}]"))

    candidates.sort(key=lambda item: (-item[0], item[1]))
    chosen: list[str] = []
    citations: list[str] = []
    seen_sentences: set[str] = set()
    for overlap, sentence, citation in candidates:
        if len(chosen) >= max_sentences:
            break
        if overlap <= 0:
            break
        if sentence in seen_sentences:
            continue
        seen_sentences.add(sentence)
        chosen.append(sentence)
        if citation not in citations:
            citations.append(citation)

    if not chosen:
        return Answer(
            text="上下文里没有与问题字面重合的答句，未作答。",
            citations=[],
            used_context=True,
        )

    text = " ".join(chosen) + " " + " ".join(citations)
    return Answer(text=text, citations=citations, used_context=True)


def format_context(context: list[Hit]) -> str:
    """拼上下文：每段带 doc_id#chunk_id，方便回答阶段抽句与引用。"""
    return "\n".join(f"[{hit.doc_id}#{hit.chunk_id.split('#')[-1]}] {hit.text}" for hit in context)


def parse_citations(text: str) -> list[str]:
    return [f"{doc}#{chunk}" for doc, chunk in _REF.findall(text)]
