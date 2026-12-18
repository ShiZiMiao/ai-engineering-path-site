"""Retrieval metrics used by the chapter 18 labs."""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable

import numpy as np

from data import Listing


def relevant_indices(listings: list[Listing], query_index: int) -> set[int]:
    family = listings[query_index].family_id
    return {
        index
        for index, item in enumerate(listings)
        if index != query_index and item.family_id == family
    }


def topk_order(scores: np.ndarray, query_index: int, k: int) -> list[int]:
    row = scores.copy()
    row[query_index] = -np.inf
    if k >= len(row):
        return np.argsort(-row).tolist()
    candidates = np.argpartition(-row, k)[:k]
    return candidates[np.argsort(-row[candidates])].tolist()


def recall_at_k(order: Iterable[int], relevant: set[int], k: int) -> float:
    return float(any(index in relevant for index in list(order)[:k]))


def reciprocal_rank(order: Iterable[int], relevant: set[int]) -> float:
    for rank, index in enumerate(order, start=1):
        if index in relevant:
            return 1.0 / rank
    return 0.0


def ndcg_at_k(order: Iterable[int], relevant: set[int], k: int) -> float:
    """Binary-relevance nDCG@k, summing every relevant item in the top-k."""
    ranked = list(order)[:k]
    dcg = sum(
        1.0 / math.log2(rank + 1) for rank, index in enumerate(ranked, start=1) if index in relevant
    )
    ideal_hits = min(len(relevant), k)
    idcg = sum(1.0 / math.log2(rank + 1) for rank in range(1, ideal_hits + 1))
    return dcg / idcg if idcg else 0.0


def evaluate_rankings(
    rankings: list[list[int]],
    listings: list[Listing],
    query_indices: list[int],
    ks: tuple[int, ...] = (1, 5, 10),
) -> dict[str, float | int]:
    if len(rankings) != len(query_indices):
        raise ValueError("rankings and query_indices must have the same length")
    sums = {f"recall@{k}": 0.0 for k in ks}
    mrr = 0.0
    ndcg = 0.0
    evaluated = 0
    no_positive = 0
    for order, query_index in zip(rankings, query_indices, strict=True):
        relevant = relevant_indices(listings, query_index)
        if not relevant:
            no_positive += 1
            continue
        evaluated += 1
        for k in ks:
            sums[f"recall@{k}"] += recall_at_k(order, relevant, k)
        mrr += reciprocal_rank(order, relevant)
        ndcg += ndcg_at_k(order, relevant, 10)
    denominator = max(evaluated, 1)
    result: dict[str, float | int] = {
        "queries": evaluated,
        "no_positive_queries": no_positive,
        "candidate_pool": len(listings) - 1,  # exclude the query itself
        "mrr": mrr / denominator,
        "ndcg@10": ndcg / denominator,
    }
    for key, value in sums.items():
        result[key] = value / denominator
    return result


def evaluate_dense(
    embeddings: np.ndarray,
    listings: list[Listing],
    query_indices: list[int],
    k: int = 50,
) -> list[list[int]]:
    scores = embeddings @ embeddings.T
    return [topk_order(scores, index, k) for index in query_indices]


def ann_recall(ann_orders: list[list[int]], exact_orders: list[list[int]], k: int) -> float:
    values = []
    for ann, exact in zip(ann_orders, exact_orders, strict=True):
        values.append(len(set(ann[:k]) & set(exact[:k])) / k)
    return float(np.mean(values)) if values else 0.0


def percentile(values: Iterable[float], q: float) -> float:
    data = np.asarray(list(values), dtype=np.float64)
    if data.size == 0:
        return 0.0
    return float(np.percentile(data, q))


def group_metrics(
    rankings: list[list[int]],
    listings: list[Listing],
    query_indices: list[int],
    key: Callable[[Listing], str],
) -> dict[str, dict[str, float | int]]:
    groups: dict[str, list[int]] = {}
    for position, query_index in enumerate(query_indices):
        name = key(listings[query_index])
        groups.setdefault(name, []).append(position)
    result: dict[str, dict[str, float | int]] = {}
    for name, positions in sorted(groups.items()):
        subset_rankings = [rankings[position] for position in positions]
        subset_queries = [query_indices[position] for position in positions]
        result[name] = evaluate_rankings(subset_rankings, listings, subset_queries)
    return result
