"""A2 混合作答：抽取式回答教学桩 + 引用绑定 + 支持校验 + 不可答拒答。

回答桩与 A1 同口径：只从命中片段里选与问题字面重合的答句，附 `[doc_id#cXX]` 引用，
不生成新句子、不是 LLM。A2 新增治理：
- **引用绑定**：回答里的引用必须来自本次上下文，且能翻回真实块；
- **支持校验**：答句必须被所引片段字面支持，否则去掉引用（不是有据回答）；
- **不可答拒答**：上下文没有依据时输出“无法确认”，不拿最相近片段充数；
- **版本与冲突**：同一文档/规则出现多个 `version` 时取当前版本，冲突显式标出。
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
    refused: bool
    conflict: bool = False


def _sentences(text: str) -> list[str]:
    pieces = [piece.strip() for piece in _SENTENCE_SPLIT.split(text) if piece.strip()]
    return pieces or [text.strip()]


def _gram_set(text: str) -> set[str]:
    tokens = tokenize(text)
    grams: set[str] = set(tokens)
    for index in range(0, len(tokens) - 1):
        grams.add("".join(tokens[index : index + 2]))
    return grams


def _citation_for(hit: Hit) -> str:
    return f"[{hit.doc_id}#{hit.chunk_id.split('#')[-1]}]"


def citation_supported(sentence: str, hit_text: str, threshold: float = 0.5) -> bool:
    """规则支持校验：答句的字符 1-2 元 n-gram 至少有 threshold 比例出现在被引片段里。"""
    sentence_grams = _gram_set(sentence)
    if not sentence_grams:
        return False
    hit_grams = _gram_set(hit_text)
    return len(sentence_grams & hit_grams) / len(sentence_grams) >= threshold


def detect_conflicts(hits: list[Hit], versions: dict[str, str] | None = None) -> tuple[bool, str]:
    """版本与冲突：同一类规则命中多个不同 version 或内容互相矛盾时标出（占位实现）。"""
    versions = versions or {}
    hit_versions = {versions.get(hit.doc_id) for hit in hits if hit.doc_id in versions}
    hit_versions.discard(None)
    if len(hit_versions) > 1:
        return True, f"命中片段的版本不一致：{sorted(hit_versions)}；请按当前版本核对。"
    # 规则条件相反（例如“7 天无理由退货”与“不支持无理由退货”）属于明显冲突；
    # 本教学数据只有 4 条规则，这里只检查是否同时命中“无理由退货”的否定表述。
    joined = "\n".join(hit.text for hit in hits)
    if "不支持无理由退货" in joined and "7 天无理由退货" in joined:
        return True, "命中片段出现互相矛盾的退换货表述，需人工确认。"
    return False, ""


def answer_from_context(
    context: list[Hit],
    query: str,
    *,
    max_sentences: int = 1,
    versions: dict[str, str] | None = None,
) -> Answer:
    """从上下文选答句并绑定引用；无依据时拒答；支持校验不通过则去引用。"""
    if not context:
        return Answer(
            text="上下文为空：无法确认，未作答。",
            citations=[],
            used_context=False,
            refused=True,
        )

    conflict, note = detect_conflicts(context, versions)
    query_grams = _gram_set(query)
    candidates: list[tuple[int, str, Hit]] = []
    for hit in context:
        for sentence in _sentences(hit.text):
            if sentence.startswith("问："):
                continue
            overlap = len(query_grams & _gram_set(sentence))
            candidates.append((overlap, sentence, hit))

    candidates.sort(key=lambda item: (-item[0], item[1], item[2].chunk_id))
    chosen: list[str] = []
    citations: list[str] = []
    seen_sentences: set[str] = set()
    for overlap, sentence, hit in candidates:
        if len(chosen) >= max_sentences:
            break
        if overlap <= 0:
            break
        if sentence in seen_sentences:
            continue
        seen_sentences.add(sentence)
        if not citation_supported(sentence, hit.text):
            # 答句不被所引片段支持：去掉引用，不算有据回答。
            chosen.append(sentence)
            continue
        chosen.append(sentence)
        citation = _citation_for(hit)
        if citation not in citations:
            citations.append(citation)

    if not chosen:
        return Answer(
            text="上下文里没有与问题字面重合的答句，无法确认，未作答。",
            citations=[],
            used_context=True,
            refused=True,
        )
    text = " ".join(chosen) + (" " + " ".join(citations) if citations else "")
    if conflict:
        text = text + f"（{note}）"
    return Answer(
        text=text,
        citations=citations,
        used_context=True,
        refused=not citations,
        conflict=conflict,
    )


def format_context(context: list[Hit]) -> str:
    """拼上下文：每段带 doc_id#chunk_id，方便回答阶段抽句与引用。"""
    return "\n".join(f"{_citation_for(hit)} {hit.text}" for hit in context)


def parse_citations(text: str) -> list[str]:
    return [f"{doc}#c{chunk}" for doc, chunk in _REF.findall(text)]


def verify_citations(text: str, context: list[Hit]) -> tuple[bool, list[str]]:
    """核对回答里的每条引用都来自本次上下文，返回（是否全部合法，非法引用列表）。"""
    valid = {f"{hit.doc_id}#{hit.chunk_id.split('#')[-1]}" for hit in context}
    issues: list[str] = []
    for citation in parse_citations(text):
        if citation not in valid:
            issues.append(citation)
    return (not issues), issues
