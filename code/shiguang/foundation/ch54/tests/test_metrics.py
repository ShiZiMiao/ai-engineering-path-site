"""Tests for chapter 18 retrieval metrics."""

from __future__ import annotations

import math

import pytest

from data import Listing
from main import METRIC_FIELDS
from metrics import ann_recall, evaluate_rankings, ndcg_at_k, recall_at_k, reciprocal_rank


def make_listing(listing_id: str, family_id: str) -> Listing:
    return Listing(
        listing_id=listing_id,
        family_id=family_id,
        title=listing_id,
        desc="",
        category="数码",
        condition="九成新",
        is_accessory=0,
        confusable_with="",
    )


def test_recall_mrr_ndcg_hand_calculated() -> None:
    relevant = {1}
    order = [2, 1, 3]
    assert recall_at_k(order, relevant, 1) == 0.0
    assert recall_at_k(order, relevant, 2) == 1.0
    assert reciprocal_rank(order, relevant) == pytest.approx(0.5)
    assert ndcg_at_k(order, relevant, 10) == pytest.approx(1.0 / math.log2(3))


def test_ndcg_sums_all_relevant_items() -> None:
    assert ndcg_at_k([1, 2, 3], {1, 2}, 3) == pytest.approx(1.0)
    expected = (1.0 + 1.0 / math.log2(4)) / (1.0 + 1.0 / math.log2(3))
    assert ndcg_at_k([1, 3, 2], {1, 2}, 3) == pytest.approx(expected)


def test_evaluate_rankings_reports_family_hit() -> None:
    listings = [
        make_listing("A1", "A"),
        make_listing("A2", "A"),
        make_listing("B1", "B"),
        make_listing("B2", "B"),
        make_listing("C1", "C"),
        make_listing("C2", "C"),
    ]
    rankings = [[1, 2], [3, 2], [5, 4]]
    metrics = evaluate_rankings(rankings, listings, [0, 2, 4], ks=(1, 5))
    assert set(metrics) <= set(METRIC_FIELDS)
    assert metrics["queries"] == 3
    assert metrics["candidate_pool"] == 5
    assert metrics["recall@1"] == pytest.approx(3 / 3)
    assert metrics["recall@5"] == pytest.approx(1.0)
    assert metrics["mrr"] == pytest.approx(1.0)


def test_ann_recall() -> None:
    assert ann_recall([[1, 2, 3]], [[1, 2, 4]], 3) == pytest.approx(2 / 3)
    assert ann_recall([[1, 2, 3]], [[1, 2, 3]], 3) == pytest.approx(1.0)
