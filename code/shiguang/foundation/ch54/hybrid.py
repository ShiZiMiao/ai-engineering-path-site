"""Sparse, dense, and hybrid retrieval for chapter 18."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from bm25 import BM25Index
from data import Listing
from embed import listing_text
from metrics import evaluate_rankings, group_metrics


def dense_rankings(
    embeddings: np.ndarray,
    listings: list[Listing],
    query_indices: list[int],
    top_k: int = 50,
) -> list[list[int]]:
    rankings: list[list[int]] = []
    for query_index in query_indices:
        scores = embeddings @ embeddings[query_index]
        scores[query_index] = -np.inf
        take = min(top_k + 1, len(scores))
        candidates = np.argpartition(-scores, take - 1)[:take]
        order = candidates[np.argsort(-scores[candidates])].tolist()
        rankings.append([index for index in order if index != query_index][:top_k])
    return rankings


def bm25_rankings(
    index: BM25Index,
    listings: list[Listing],
    query_indices: list[int],
    top_k: int = 50,
) -> list[list[int]]:
    rankings: list[list[int]] = []
    for query_index in query_indices:
        query = listing_text(listings[query_index].title, listings[query_index].desc)
        rankings.append(index.search(query, k=top_k, exclude=query_index))
    return rankings


def rrf(ranked_lists: list[list[int]], k: int = 60, top_k: int = 50) -> list[int]:
    """Reciprocal rank fusion; dedupe by document id."""
    scores: dict[int, float] = {}
    for ranked in ranked_lists:
        for rank, doc_id in enumerate(ranked, start=1):
            scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (k + rank)
    return sorted(scores, key=lambda doc_id: (-scores[doc_id], doc_id))[:top_k]


def fuse_rankings(
    sparse: list[list[int]], dense: list[list[int]], k: int = 60, top_k: int = 50
) -> list[list[int]]:
    return [rrf([left, right], k=k, top_k=top_k) for left, right in zip(sparse, dense, strict=True)]


@dataclass
class RetrievalReport:
    names: list[str]
    rankings: dict[str, list[list[int]]]
    metrics: dict[str, dict[str, float | int]]


def build_report(
    listings: list[Listing],
    embeddings: np.ndarray,
    query_indices: list[int],
    rrf_k: int = 60,
    top_k: int = 50,
    bm25_k1: float = 1.5,
    bm25_b: float = 0.75,
) -> RetrievalReport:
    docs = [listing_text(item.title, item.desc) for item in listings]
    sparse_index = BM25Index(docs, k1=bm25_k1, b=bm25_b)
    sparse = bm25_rankings(sparse_index, listings, query_indices, top_k=top_k)
    dense = dense_rankings(embeddings, listings, query_indices, top_k=top_k)
    hybrid = fuse_rankings(sparse, dense, k=rrf_k, top_k=top_k)
    rankings = {"bm25": sparse, "dense": dense, "hybrid": hybrid}
    metrics = {
        name: evaluate_rankings(values, listings, query_indices)
        for name, values in rankings.items()
    }
    return RetrievalReport(list(rankings), rankings, metrics)


def tune_rrf_k(
    listings: list[Listing],
    embeddings: np.ndarray,
    val_indices: list[int],
    candidates: list[int],
    top_k: int = 50,
    bm25_k1: float = 1.5,
    bm25_b: float = 0.75,
) -> tuple[int, dict[int, float]]:
    docs = [listing_text(item.title, item.desc) for item in listings]
    sparse_index = BM25Index(docs, k1=bm25_k1, b=bm25_b)
    sparse = bm25_rankings(sparse_index, listings, val_indices, top_k=top_k)
    dense = dense_rankings(embeddings, listings, val_indices, top_k=top_k)
    scores: dict[int, float] = {}
    for k in candidates:
        hybrid = fuse_rankings(sparse, dense, k=k, top_k=top_k)
        metrics = evaluate_rankings(hybrid, listings, val_indices)
        scores[k] = float(metrics["mrr"])
    best = max(scores, key=lambda k: (scores[k], -k))
    return best, scores


def filter_experiment(
    listings: list[Listing],
    embeddings: np.ndarray,
    test_indices: list[int],
    category: str = "数码",
    top_k: int = 50,
    rrf_k: int = 60,
    bm25_k1: float = 1.5,
    bm25_b: float = 0.75,
) -> list[dict[str, object]]:
    """Compare pre-filter and post-filter with a category condition."""
    docs = [listing_text(item.title, item.desc) for item in listings]
    sparse_index = BM25Index(docs, k1=bm25_k1, b=bm25_b)
    rows: list[dict[str, object]] = []
    selected = [index for index in test_indices if listings[index].category == category]
    if not selected:
        return rows
    allowed = {index for index, item in enumerate(listings) if item.category == category}
    for mode in ("pre", "post"):
        counts: list[int] = []
        hits = 0
        for query_index in selected:
            query = listing_text(listings[query_index].title, listings[query_index].desc)
            dense_scores = embeddings @ embeddings[query_index]
            dense_scores[query_index] = -np.inf
            dense_order = [
                index for index in np.argsort(-dense_scores).tolist() if index != query_index
            ]
            if mode == "pre":
                sparse = [
                    index
                    for index in sparse_index.search(query, k=len(listings), exclude=query_index)
                    if index in allowed
                ][:top_k]
                dense = [index for index in dense_order if index in allowed][:top_k]
                fused = rrf([sparse, dense], k=rrf_k, top_k=top_k)
            else:
                sparse = sparse_index.search(query, k=top_k, exclude=query_index)
                dense = dense_order[:top_k]
                fused = rrf([sparse, dense], k=rrf_k, top_k=top_k)
                fused = [index for index in fused if index in allowed][:top_k]
            counts.append(len(fused))
            relevant = {
                index
                for index, item in enumerate(listings)
                if index != query_index and item.family_id == listings[query_index].family_id
            }
            hits += int(any(index in relevant for index in fused[:5]))
        rows.append(
            {
                "mode": mode,
                "queries": len(selected),
                "mean_results": sum(counts) / len(counts),
                "min_results": min(counts),
                "recall@5": hits / len(selected),
            }
        )
    return rows


def grouped_report(
    rankings: list[list[int]],
    listings: list[Listing],
    query_indices: list[int],
) -> dict[str, dict[str, dict[str, float | int]]]:
    return {
        "category": group_metrics(rankings, listings, query_indices, lambda item: item.category),
        "kind": group_metrics(
            rankings,
            listings,
            query_indices,
            lambda item: "accessory" if item.is_accessory else "main",
        ),
    }
