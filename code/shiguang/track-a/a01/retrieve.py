"""精确余弦 top-k 与 dev 上的 Recall@3、MRR 读数。

全部 60 篇 KB 入索引；KB.split 不作过滤。
评测切分只按 RQ.split：dev 20 / test 10；dev 调参，test 只评一次。
"""

from __future__ import annotations

from chunk import Chunk
from dataclasses import dataclass

from data import RQQuery
from embed import EmbedConfig, cosine, embed_text


@dataclass(frozen=True)
class Hit:
    chunk_id: str
    doc_id: str
    score: float
    text: str


@dataclass
class Index:
    chunks: list[Chunk]
    vectors: list[list[float]]
    config: EmbedConfig


def build_index(chunks: list[Chunk], config: EmbedConfig | None = None) -> Index:
    config = config or EmbedConfig()
    vectors = [embed_text(chunk["text"], config) for chunk in chunks]
    return Index(chunks=chunks, vectors=vectors, config=config)


def search(index: Index, query: str, top_k: int = 3) -> list[Hit]:
    """按余弦相似度排序；分数相同按 chunk_id 升序，保证确定性。"""
    query_vector = embed_text(query, index.config)
    scored = [
        (cosine(query_vector, vector), chunk["chunk_id"], chunk)
        for chunk, vector in zip(index.chunks, index.vectors, strict=True)
    ]
    scored.sort(key=lambda item: (-item[0], item[1]))
    return [
        Hit(
            chunk_id=chunk["chunk_id"],
            doc_id=chunk["doc_id"],
            score=score,
            text=chunk["text"],
        )
        for score, _, chunk in scored[:top_k]
    ]


def recall_at_k(hits: list[Hit], gold_doc_ids: list[str], k: int = 3) -> float:
    """top-k 的 doc_id 集合是否与 gold 有交集。"""
    hit_docs = {hit.doc_id for hit in hits[:k]}
    return 1.0 if hit_docs & set(gold_doc_ids) else 0.0


def reciprocal_rank(hits: list[Hit], gold_doc_ids: list[str]) -> float:
    """第一条命中 gold 文档的排名倒数；未命中为 0。"""
    gold = set(gold_doc_ids)
    for rank, hit in enumerate(hits, start=1):
        if hit.doc_id in gold:
            return 1.0 / rank
    return 0.0


def evaluate(index: Index, queries: list[RQQuery], top_k: int = 3) -> dict[str, object]:
    rows: list[dict[str, object]] = []
    recall_sum = 0.0
    rr_sum = 0.0
    for query in queries:
        hits = search(index, query["query"], top_k=top_k)
        recall = recall_at_k(hits, query["gold_doc_ids"], k=top_k)
        rr = reciprocal_rank(hits, query["gold_doc_ids"])
        recall_sum += recall
        rr_sum += rr
        rows.append(
            {
                "query_id": query["query_id"],
                "query": query["query"],
                "gold_doc_ids": query["gold_doc_ids"],
                "top_doc_ids": [hit.doc_id for hit in hits],
                "recall_at_k": recall,
                "reciprocal_rank": rr,
            }
        )
    count = len(queries)
    return {
        "queries": count,
        "top_k": top_k,
        "recall_at_k": round(recall_sum / count, 4) if count else 0.0,
        "mrr": round(rr_sum / count, 4) if count else 0.0,
        "rows": rows,
    }
