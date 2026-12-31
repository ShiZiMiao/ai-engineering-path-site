from __future__ import annotations

import sqlite3

import pytest

from practice import (
    count_completed_lines,
    find_unmatched_items,
    gmv_by_category,
    share_by_item,
    top_items_per_category,
)


@pytest.mark.skip(reason="TODO: 填完 practice.py 后去掉 skip")
def test_count_completed_lines(db: sqlite3.Connection) -> None:
    assert count_completed_lines(db) == 44


@pytest.mark.skip(reason="TODO: 填完 practice.py 后去掉 skip")
def test_gmv_by_category(db: sqlite3.Connection) -> None:
    assert gmv_by_category(db) == [
        ("数码", 5760.0),
        ("家具", 1440.0),
        ("生活用品", 610.0),
        ("未匹配", 150.0),
        ("图书", 100.0),
    ]


@pytest.mark.skip(reason="TODO: 填完 practice.py 后去掉 skip")
def test_top_items_per_category(db: sqlite3.Connection) -> None:
    assert top_items_per_category(db) == [
        ("数码", "SP003", 3360.0),
        ("数码", "SP001", 1680.0),
        ("家具", "SP007", 1000.0),
        ("家具", "SP006", 440.0),
        ("生活用品", "SP002", 450.0),
        ("生活用品", "SP005", 160.0),
        ("图书", "SP004", 100.0),
        ("未匹配", "SP099", 150.0),
    ]


@pytest.mark.skip(reason="TODO: 填完 practice.py 后去掉 skip")
def test_find_unmatched_items(db: sqlite3.Connection) -> None:
    assert find_unmatched_items(db) == ["SP099"]


@pytest.mark.skip(reason="TODO: 填完 practice.py 后去掉 skip")
def test_share_by_item(db: sqlite3.Connection) -> None:
    rows = share_by_item(db)
    assert len(rows) == 9
    totals: dict[str, float] = {}
    for category, _, share in rows:
        totals[category] = totals.get(category, 0.0) + share
    for total in totals.values():
        assert total == pytest.approx(100.0, abs=0.1)
