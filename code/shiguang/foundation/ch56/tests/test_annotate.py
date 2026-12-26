"""Tests for the constructed annotation simulation."""

from __future__ import annotations

from annotate import adjudicate, agreement, simulate_labeler


def _fixture():
    item_map = {
        "IT0001": {
            "item_id": "IT0001",
            "category": "键盘",
            "color": "红色",
            "condition": "九成新",
            "text": "M42",
            "n_views": "2",
            "split": "train",
        },
        "IT0002": {
            "item_id": "IT0002",
            "category": "耳机",
            "color": "蓝色",
            "condition": "八成新",
            "text": "",
            "n_views": "2",
            "split": "train",
        },
    }
    image_rows = [
        {"image_id": "IM0001", "item_id": "IT0001", "split": "train", "lighting": "neutral"},
        {"image_id": "IM0002", "item_id": "IT0001", "split": "train", "lighting": "warm"},
        {"image_id": "IM0003", "item_id": "IT0002", "split": "train", "lighting": "cool"},
    ]
    return image_rows, item_map


def test_simulated_labelers_align() -> None:
    image_rows, item_map = _fixture()
    a1 = simulate_labeler(image_rows, item_map, "A1", seed=2003)
    a2 = simulate_labeler(image_rows, item_map, "A2", seed=2003)
    assert len(a1) == len(a2) == len(image_rows)
    report = agreement(image_rows, a1, a2, item_map)
    assert report["n"] == 3
    assert 0.0 <= report["dispute_rate"] <= 1.0
    for dim in ("category", "color", "condition"):
        assert 0.0 <= report["dims"][dim]["raw_agreement"] <= 1.0
        assert -1.0 <= report["dims"][dim]["kappa"] <= 1.0
    assert report["dims"]["text"]["n"] == 2


def test_gold_is_complete() -> None:
    image_rows, item_map = _fixture()
    a1 = simulate_labeler(image_rows, item_map, "A1", seed=2003)
    a2 = simulate_labeler(image_rows, item_map, "A2", seed=2003)
    gold, gold_vs_truth = adjudicate(image_rows, item_map, a1, a2)
    assert len(gold) == len(image_rows)
    for row in gold:
        for dim in ("category", "color", "condition", "text"):
            assert f"gold_{dim}" in row
        for dim in ("category", "color", "condition"):
            assert row[f"gold_{dim}"] in {
                "键盘",
                "耳机",
                "锅具",
                "图书",
                "红色",
                "蓝色",
                "灰色",
                "九成新",
                "八成新",
            }
        assert isinstance(row["gold_text"], str)
    assert 0.0 <= gold_vs_truth["joint"] <= 1.0
