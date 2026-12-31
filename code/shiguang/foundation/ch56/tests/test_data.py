"""Tests for the chapter 20 data plan and rendering."""

from __future__ import annotations

import csv
from collections import Counter

from data import make_dataset, plan_items


def test_plan_counts() -> None:
    items = plan_items()
    assert len(items) == 120
    assert Counter(item["split"] for item in items) == {"train": 72, "val": 24, "test": 24}
    assert Counter(item["n_views"] for item in items) == {3: 60, 2: 60}
    assert Counter(item["category"] for item in items) == {
        "键盘": 30,
        "耳机": 30,
        "锅具": 30,
        "图书": 30,
    }
    assert Counter(item["color"] for item in items) == {"红色": 40, "蓝色": 40, "灰色": 40}
    assert Counter(item["condition"] for item in items) == {"九成新": 60, "八成新": 60}
    text_items = [item for item in items if item["text"]]
    assert len(text_items) == 40
    assert sum(item["n_views"] for item in text_items) == 100


def test_plan_split_counts() -> None:
    items = plan_items()
    by_item = {item["item_id"]: item["split"] for item in items}
    assert len(by_item) == len(items)
    for split, count in (("train", 72), ("val", 24), ("test", 24)):
        assert sum(1 for value in by_item.values() if value == split) == count


def test_item_split_is_disjoint(tmp_path) -> None:
    make_dataset(tmp_path, item_limit=40)
    with (tmp_path / "images.csv").open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    by_item: dict[str, set[str]] = {}
    for row in rows:
        by_item.setdefault(row["item_id"], set()).add(row["split"])
    assert by_item
    assert all(len(splits) == 1 for splits in by_item.values())


def test_small_dataset(tmp_path) -> None:
    summary = make_dataset(tmp_path, item_limit=20)
    assert summary["items"] == 20
    assert summary["images"] == sum(item["n_views"] for item in plan_items()[:20])
    assert (tmp_path / "items.csv").exists()
    assert (tmp_path / "images.csv").exists()
    assert (tmp_path / "summary.json").exists()
    assert len(list((tmp_path / "images").glob("*.png"))) == summary["images"]
    with (tmp_path / "images.csv").open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    by_item: dict[str, set[str]] = {}
    for row in rows:
        by_item.setdefault(row["item_id"], set()).add(row["split"])
    assert by_item, "images.csv must contain rows"
    assert all(len(splits) == 1 for splits in by_item.values())
