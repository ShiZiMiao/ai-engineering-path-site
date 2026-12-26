"""Exact and IVF search for the chapter 18 ANN lab."""

from __future__ import annotations

import time
from dataclasses import dataclass

import numpy as np

from metrics import ann_recall, percentile


def exact_topk(vectors: np.ndarray, queries: np.ndarray, k: int) -> tuple[list[list[int]], float]:
    """Exact cosine top-k; vectors are already normalized."""
    started = time.perf_counter()
    orders = []
    for query in queries:
        scores = vectors @ query
        if k >= len(scores):
            order = np.argsort(-scores).tolist()
        else:
            candidates = np.argpartition(-scores, k)[:k]
            order = candidates[np.argsort(-scores[candidates])].tolist()
        orders.append(order)
    elapsed = time.perf_counter() - started
    return orders, elapsed


@dataclass
class IVFIndex:
    centroids: np.ndarray
    lists: list[np.ndarray]
    build_seconds: float
    index_bytes: int
    memory_bytes: int


def build_ivf(vectors: np.ndarray, nlist: int, seed: int = 1801, iterations: int = 10) -> IVFIndex:
    """Build an IVF index with a small cosine k-means.

    Candidate assignment uses dot products because vectors are normalized;
    centroids are normalized after each update.
    """
    if nlist <= 0:
        raise ValueError("nlist must be positive")
    rng = np.random.default_rng(seed)
    n_vectors = vectors.shape[0]
    if nlist > n_vectors:
        raise ValueError("nlist cannot exceed the number of vectors")
    init = rng.choice(n_vectors, size=nlist, replace=False)
    centroids = vectors[init].copy()
    started = time.perf_counter()
    assignments = np.zeros(n_vectors, dtype=np.int32)
    for _ in range(iterations):
        similarity = vectors @ centroids.T
        assignments = np.argmax(similarity, axis=1).astype(np.int32)
        for cluster in range(nlist):
            members = vectors[assignments == cluster]
            if len(members) == 0:
                centroids[cluster] = vectors[rng.integers(0, n_vectors)]
            else:
                centroid = members.mean(axis=0)
                norm = float(np.linalg.norm(centroid))
                centroids[cluster] = (
                    centroid / norm if norm else vectors[rng.integers(0, n_vectors)]
                )
    lists = [np.where(assignments == cluster)[0].astype(np.int32) for cluster in range(nlist)]
    build_seconds = time.perf_counter() - started
    index_bytes = centroids.nbytes + sum(item.nbytes for item in lists)
    memory_bytes = vectors.nbytes + index_bytes
    return IVFIndex(
        centroids=centroids,
        lists=lists,
        build_seconds=build_seconds,
        index_bytes=index_bytes,
        memory_bytes=memory_bytes,
    )


def search_ivf(
    index: IVFIndex,
    vectors: np.ndarray,
    query: np.ndarray,
    nprobe: int,
    k: int,
) -> list[int]:
    if nprobe <= 0:
        raise ValueError("nprobe must be positive")
    nprobe = min(nprobe, len(index.centroids))
    centroid_scores = index.centroids @ query
    if nprobe >= len(centroid_scores):
        chosen = np.arange(len(centroid_scores))
    else:
        chosen = np.argpartition(-centroid_scores, nprobe)[:nprobe]
    if len(chosen):
        candidates = np.concatenate([index.lists[cluster] for cluster in chosen])
    else:
        candidates = np.array([], dtype=np.int32)
    if len(candidates) == 0:
        return []
    scores = vectors[candidates] @ query
    take = min(k, len(candidates))
    if take >= len(scores):
        order = np.argsort(-scores)
    else:
        top = np.argpartition(-scores, take)[:take]
        order = top[np.argsort(-scores[top])]
    return candidates[order].tolist()


def _scanned(index: IVFIndex, query: np.ndarray, nprobe: int) -> int:
    nprobe = min(nprobe, len(index.centroids))
    centroid_scores = index.centroids @ query
    chosen = np.argsort(-centroid_scores)[:nprobe]
    return sum(len(index.lists[cluster]) for cluster in chosen)


def benchmark_ivf(
    vectors: np.ndarray,
    queries: np.ndarray,
    exact_orders: list[list[int]],
    index: IVFIndex,
    k: int,
    nprobe: int,
    repeats: int = 20,
) -> dict[str, float]:
    """Measure recall against exact top-k and per-query latency."""
    for query in queries[:3]:
        search_ivf(index, vectors, query, nprobe, k)
    ann_orders: list[list[int]] = []
    times: list[float] = []
    scanned_fractions: list[float] = []
    for query in queries:
        started = time.perf_counter()
        order = search_ivf(index, vectors, query, nprobe, k)
        times.append(time.perf_counter() - started)
        ann_orders.append(order)
        scanned_fractions.append(_scanned(index, query, nprobe) / len(vectors))
    # Repeat a subset to reduce one-off noise without rescanning every query.
    repeated: list[float] = []
    repeat_queries = queries[: min(20, len(queries))]
    for _ in range(max(repeats, 1)):
        for query in repeat_queries:
            started = time.perf_counter()
            search_ivf(index, vectors, query, nprobe, k)
            repeated.append(time.perf_counter() - started)
    return {
        "ann_recall@10": ann_recall(ann_orders, exact_orders, k),
        "latency_median_ms": percentile(times, 50) * 1000.0,
        "latency_p95_ms": percentile(times, 95) * 1000.0,
        "repeat_median_ms": percentile(repeated, 50) * 1000.0,
        "repeat_p95_ms": percentile(repeated, 95) * 1000.0,
        "scanned_fraction": float(np.mean(scanned_fractions)),
    }
