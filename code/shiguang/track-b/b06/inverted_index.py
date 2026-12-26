"""b06 倒排索引（教学最小实现）。

合成夹具，不是数据集；不用于业务读数、不进入案例圣经。
倒排索引结构：词项（term）→ postings（文档下标 → 词频）；不建 ANN 索引。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Sequence

from query import tokenize


@dataclass(frozen=True)
class InvertedIndex:
    """倒排索引：词项到 postings 的映射，以及每篇文档的词项数与平均长度。"""

    doc_ids: list[str]
    postings: dict[str, dict[int, int]]
    doc_len: list[int]
    avgdl: float
    n_docs: int


def document_text(doc: dict[str, Any]) -> str:
    """文档可检索文本：标题 + 描述（合成夹具的字段）。"""
    return f"{doc.get('title', '')} {doc.get('description', '')}"


def build_inverted_index(docs: Sequence[dict[str, Any]]) -> InvertedIndex:
    """从文档列表构建倒排索引；同一批文档每次构建结果一致。"""
    if not docs:
        raise ValueError("build_inverted_index 至少需要一篇文档")
    doc_ids: list[str] = []
    postings: dict[str, dict[int, int]] = {}
    doc_len: list[int] = []
    for doc_idx, doc in enumerate(docs):
        doc_ids.append(str(doc["doc_id"]))
        tokens = tokenize(document_text(doc))
        doc_len.append(len(tokens))
        for token in tokens:
            bucket = postings.setdefault(token, {})
            bucket[doc_idx] = bucket.get(doc_idx, 0) + 1
    avgdl = sum(doc_len) / len(doc_len)
    return InvertedIndex(
        doc_ids=doc_ids,
        postings=postings,
        doc_len=doc_len,
        avgdl=avgdl,
        n_docs=len(docs),
    )


def postings_for(index: InvertedIndex, token: str) -> list[tuple[int, int]]:
    """取一个词项的 postings：返回 (文档下标, 词频) 列表，按文档下标升序。"""
    return sorted(index.postings.get(token, {}).items())


def candidate_doc_indices(index: InvertedIndex, tokens: Sequence[str]) -> set[int]:
    """按查询词项取 posting 并合并成候选文档下标的集合。"""
    candidates: set[int] = set()
    for token in tokens:
        candidates.update(index.postings.get(token, {}).keys())
    return candidates
