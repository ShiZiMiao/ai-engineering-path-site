from __future__ import annotations

import torch

import baseline
import data
import evaluate


def _listing(listing_id: str, family_id: str, title: str) -> data.Listing:
    return data.Listing(
        listing_id=listing_id,
        family_id=family_id,
        title=title,
        desc="",
        category="数码",
        condition="九成新",
        is_accessory=0,
        confusable_with="",
    )


def test_perfect_clusters_score_one() -> None:
    listings = [
        _listing("A1", "A", "机械键盘"),
        _listing("A2", "A", "机械键盘"),
        _listing("B1", "B", "键盘腕托"),
        _listing("B2", "B", "键盘腕托"),
    ]
    embeddings = torch.tensor([[1.0, 0.0], [0.9, 0.1], [0.0, 1.0], [0.1, 0.9]], dtype=torch.float)
    metrics = evaluate.metrics_from_embeddings(embeddings, listings)
    assert metrics["recall@1"] == 1.0
    assert metrics["recall@5"] == 1.0
    assert metrics["mrr"] == 1.0


def test_analytic_random_baseline() -> None:
    metrics = baseline.analytic_random(79, 3)
    assert abs(metrics["recall@1"] - 3 / 79) < 1e-12
    assert 0.17 < metrics["recall@5"] < 0.19
    assert 0.0 < metrics["mrr"] < 1.0


def test_lexical_metrics_shape() -> None:
    listings = [
        _listing("A1", "A", "机械键盘 青轴"),
        _listing("A2", "A", "机械键盘 茶轴"),
        _listing("B1", "B", "键盘腕托 灰色"),
        _listing("B2", "B", "键盘腕托 黑色"),
    ]
    metrics = baseline.lexical_metrics(listings)
    assert metrics["queries"] == 4
    assert 0.0 <= metrics["recall@1"] <= 1.0
    assert 0.0 <= metrics["recall@5"] <= 1.0
    assert 0.0 <= metrics["mrr"] <= 1.0
