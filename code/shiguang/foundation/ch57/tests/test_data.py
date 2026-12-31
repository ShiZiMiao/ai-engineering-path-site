"""Tests for the chapter 21 data plan and rendering."""

from __future__ import annotations

from collections import Counter

import numpy as np

from config import BACKGROUNDS, CATEGORIES, COLORS
from data import load_split_arrays, make_dataset, plan_combos, plan_images


def test_combo_plan_counts() -> None:
    combos = plan_combos()
    assert len(combos) == 24
    assert Counter(item["split"] for item in combos) == {"train": 18, "val": 3, "test": 3}
    train = [item for item in combos if item["split"] == "train"]
    assert {item["category"] for item in train} == set(CATEGORIES)
    assert {item["color"] for item in train} == set(COLORS)
    assert {item["background"] for item in train} == set(BACKGROUNDS)


def test_image_plan_counts() -> None:
    rows = plan_images(50)
    assert len(rows) == 1200
    assert len({row["image_id"] for row in rows}) == 1200
    assert Counter(row["split"] for row in rows) == {"train": 900, "val": 150, "test": 150}
    per_combo = Counter(row["combo_id"] for row in rows)
    assert set(per_combo.values()) == {50}


def test_small_dataset(tmp_path) -> None:
    summary = make_dataset(tmp_path, per_combo=5)
    assert summary["combos"] == 24
    assert summary["images"] == 120
    assert summary["splits"]["train"]["images"] == 90
    assert summary["splits"]["val"]["images"] == 15
    assert summary["splits"]["test"]["images"] == 15
    assert (tmp_path / "images.csv").exists()
    assert (tmp_path / "combos.csv").exists()
    assert (tmp_path / "summary.json").exists()
    train = load_split_arrays(tmp_path, "train")
    assert train["images"].shape == (90, 32, 32, 3)
    assert train["images"].dtype == np.float32
    assert float(train["images"].min()) >= -1.0
    assert float(train["images"].max()) <= 1.0
    assert len(train["pairs"]) == 90
