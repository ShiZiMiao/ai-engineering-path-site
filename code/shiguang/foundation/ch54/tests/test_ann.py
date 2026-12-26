"""Tests for exact and IVF search."""

from __future__ import annotations

import pytest

from ann import build_ivf, exact_topk, search_ivf
from data import make_ann_queries, make_ann_vectors
from metrics import ann_recall


def test_full_probe_matches_exact() -> None:
    vectors, _ = make_ann_vectors(count=300, dim=16, clusters=6, seed=1)
    queries = make_ann_queries(count=10, dim=16, clusters=6, seed=2, center_seed=1)
    exact, _ = exact_topk(vectors, queries, k=5)
    index = build_ivf(vectors, nlist=6, seed=1, iterations=5)
    for query, exact_order in zip(queries, exact, strict=True):
        ann_order = search_ivf(index, vectors, query, nprobe=6, k=5)
        assert set(ann_order) == set(exact_order)


def test_ann_recall_is_one_when_full_probe() -> None:
    vectors, _ = make_ann_vectors(count=100, dim=8, clusters=4, seed=3)
    queries = make_ann_queries(count=5, dim=8, clusters=4, seed=4, center_seed=3)
    exact, _ = exact_topk(vectors, queries, k=5)
    index = build_ivf(vectors, nlist=4, seed=3, iterations=5)
    approximate = [search_ivf(index, vectors, query, nprobe=4, k=5) for query in queries]
    assert ann_recall(approximate, exact, 5) == pytest.approx(1.0)


def test_invalid_nprobe() -> None:
    vectors, _ = make_ann_vectors(count=20, dim=4, clusters=2, seed=5)
    index = build_ivf(vectors, nlist=2, seed=5, iterations=2)
    with pytest.raises(ValueError):
        search_ivf(index, vectors, vectors[0], nprobe=0, k=3)
