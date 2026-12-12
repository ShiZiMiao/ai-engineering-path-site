from __future__ import annotations

import pandas as pd

from clean import normalize_keys


def test_dedup_before_normalize_misses_near_duplicates() -> None:
    raw = pd.DataFrame(
        {
            "order_id": ["O0001", "O0001"],
            "item_id": ["SP001", " SP001"],
            "quantity": [1, 1],
            "unit_price": [280, 280],
            "status": ["已完成", "已完成"],
        }
    )
    assert len(raw.drop_duplicates(subset=["order_id", "item_id"])) == 2

    normalized = normalize_keys(raw)
    assert len(normalized.drop_duplicates(subset=["order_id", "item_id"])) == 1


def test_chained_assignment_does_not_change_original() -> None:
    df = pd.DataFrame(
        {
            "order_id": ["O0001", "O0002"],
            "status": ["已完成", "已取消"],
            "amount": [280.0, 20.0],
        }
    )
    completed = df[df["status"] == "已完成"]
    completed["amount"] = 0.0
    assert df.loc[df["order_id"] == "O0001", "amount"].iloc[0] == 280.0


def test_loc_assignment_changes_original() -> None:
    df = pd.DataFrame(
        {
            "order_id": ["O0001", "O0002"],
            "status": ["已完成", "已取消"],
            "amount": [280.0, 20.0],
        }
    )
    df.loc[df["status"] == "已完成", "amount"] = 0.0
    assert df.loc[df["order_id"] == "O0001", "amount"].iloc[0] == 0.0
