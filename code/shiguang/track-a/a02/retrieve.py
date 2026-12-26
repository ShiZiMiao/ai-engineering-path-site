"""A2 混合检索：BM25 稀疏路 + 向量稠密路 + RRF 融合 + 候选池。

- 稀疏路 BM25：原理见基础册第 54 章，这里只做工程实现。两条输入路径口径一致：
  FTS5 可用时用 FTS5 只做“命中任意查询词的候选筛选”（OR 查询，不依赖 FTS 自己的
  排序），BM25 分数由本文件按同一公式统一计算；FTS5 不可用时在 Python 里按同一条件
  筛出同一候选集，再用同一公式算分，排序与分数完全一致。
- 稠密路：A1 的字符 n-gram 哈希向量（教学占位，不是语义模型），暴力余弦。
- RRF：`1/(rrf_k + rank)` 两路按名次融合，取 `candidate_n` 进候选池。
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from embed import EmbedConfig, cosine, embed_text, tokenize
from store import SQLiteStore, StoredChunk

BM25_K1 = 1.5
BM25_B = 0.75


@dataclass(frozen=True)
class Hit:
    chunk_id: str
    doc_id: str
    score: float
    text: str


@dataclass
class SearchResult:
    """一次检索的完整中间产物，便于 `ask` 打印与 badcase 对账。"""

    hits: list[Hit]  # 重排/截断后的最终 top_k
    pool: list[Hit]  # 候选池（融合后、重排前）
    bm25_rank: list[tuple[str, float]]
    vector_rank: list[tuple[str, float]]
    rrf_scores: dict[str, float]
    source: dict[str, tuple[int | None, int | None]]  # chunk_id -> (bm25_rank, vec_rank)


def bm25_scores(
    query_tokens: list[str],
    chunk_tokens: dict[str, list[str]],
) -> dict[str, float]:
    """Okapi BM25，对给定候选集合统一计算。

    `chunk_tokens` 的键是候选 chunk_id；doc_freq 与 avgdl 在传入集合上计算，
    因此 FTS5 预筛后的候选集与全量集合的分数在各自集合内可比；两条路径使用同一公式。
    """
    if not chunk_tokens or not query_tokens:
        return {chunk_id: 0.0 for chunk_id in chunk_tokens}
    total = len(chunk_tokens)
    avgdl = sum(len(tokens) for tokens in chunk_tokens.values()) / total or 1.0
    doc_freq: dict[str, int] = {}
    for tokens in chunk_tokens.values():
        for term in set(tokens):
            doc_freq[term] = doc_freq.get(term, 0) + 1
    scores: dict[str, float] = {}
    for chunk_id, tokens in chunk_tokens.items():
        tf: dict[str, int] = {}
        for term in tokens:
            tf[term] = tf.get(term, 0) + 1
        dl = len(tokens)
        score = 0.0
        for term in query_tokens:
            freq = tf.get(term, 0)
            if freq == 0:
                continue
            n = doc_freq.get(term, 0)
            idf = math.log(1.0 + (total - n + 0.5) / (n + 0.5))
            denom = freq + BM25_K1 * (1.0 - BM25_B + BM25_B * dl / avgdl)
            score += idf * (freq * (BM25_K1 + 1.0)) / denom
        scores[chunk_id] = score
    return scores


def _ranked(scores: dict[str, float], limit: int) -> list[tuple[str, float]]:
    ordered = sorted(scores.items(), key=lambda item: (-item[1], item[0]))
    return [(chunk_id, round(score, 6)) for chunk_id, score in ordered[:limit]]


def rrf_fuse(
    bm25_order: list[str],
    vector_order: list[str],
    rrf_k: int = 60,
) -> dict[str, float]:
    """Reciprocal Rank Fusion：两路按名次融合，1 起名次。"""
    fused: dict[str, float] = {}
    for ranking in (bm25_order, vector_order):
        for rank, chunk_id in enumerate(ranking, start=1):
            fused[chunk_id] = fused.get(chunk_id, 0.0) + 1.0 / (rrf_k + rank)
    return fused


def search(
    store: SQLiteStore,
    query: str,
    *,
    embed_config: EmbedConfig | None = None,
    candidate_n: int = 8,
    rrf_k: int = 60,
    branch_n: int = 20,
) -> SearchResult:
    """两路各召回 branch_n，RRF 融合取 candidate_n 候选池。"""
    embed_config = embed_config or EmbedConfig()
    chunks: list[StoredChunk] = store.all_chunks()
    by_id = {chunk.chunk_id: chunk for chunk in chunks}
    if not chunks:
        return SearchResult(
            hits=[], pool=[], bm25_rank=[], vector_rank=[], rrf_scores={}, source={}
        )

    query_tokens = tokenize(query)
    all_tokens = {chunk.chunk_id: tokenize(chunk.text) for chunk in chunks}
    # 稀疏路候选：命中任一查询词的块。FTS5 可用时由 FTS 预筛，不可用时用同一条件在
    # Python 里筛；两条路径拿到的是同一候选集合，再用同一个 BM25 公式算分，口径一致。
    candidate_ids = store.candidate_ids(query_tokens)
    if candidate_ids is None:
        query_set = set(query_tokens)
        sparse_ids = {
            chunk_id for chunk_id, tokens in all_tokens.items() if query_set & set(tokens)
        }
    else:
        sparse_ids = candidate_ids
    sparse_tokens = {
        chunk_id: all_tokens[chunk_id] for chunk_id in sparse_ids if chunk_id in all_tokens
    }
    scores = bm25_scores(query_tokens, sparse_tokens)
    bm25_rank = _ranked(scores, branch_n)

    # 稠密路：暴力余弦（向量从 SQLite 读出）。
    query_vector = embed_text(query, embed_config)
    vectors = store.vectors()
    cosine_scores: dict[str, float] = {}
    for chunk_id, stored in vectors.items():
        chunk = by_id.get(chunk_id)
        if chunk is None:
            continue
        cosine_scores[chunk_id] = cosine(query_vector, stored)
    vector_rank = _ranked(cosine_scores, branch_n)

    fused = rrf_fuse(
        [chunk_id for chunk_id, _ in bm25_rank],
        [chunk_id for chunk_id, _ in vector_rank],
        rrf_k=rrf_k,
    )
    ordered_ids = sorted(fused.items(), key=lambda item: (-item[1], item[0]))[:candidate_n]

    bm25_pos = {chunk_id: index for index, (chunk_id, _) in enumerate(bm25_rank, start=1)}
    vector_pos = {chunk_id: index for index, (chunk_id, _) in enumerate(vector_rank, start=1)}
    pool: list[Hit] = []
    source: dict[str, tuple[int | None, int | None]] = {}
    for chunk_id, fused_score in ordered_ids:
        chunk = by_id[chunk_id]
        pool.append(
            Hit(
                chunk_id=chunk_id, doc_id=chunk.doc_id, score=round(fused_score, 6), text=chunk.text
            )
        )
        source[chunk_id] = (bm25_pos.get(chunk_id), vector_pos.get(chunk_id))
    return SearchResult(
        hits=pool,
        pool=pool,
        bm25_rank=bm25_rank,
        vector_rank=vector_rank,
        rrf_scores={chunk_id: round(score, 6) for chunk_id, score in fused.items()},
        source=source,
    )
