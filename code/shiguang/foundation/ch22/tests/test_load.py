from __future__ import annotations

import pytest

from load import load_dataset


@pytest.fixture(scope="module")
def dataset():
    return load_dataset()


def test_frozen_counts(dataset) -> None:
    _, report = dataset
    assert report == {
        "raw_rows": 60,
        "clean_rows": 56,
        "duplicate_rows": 4,
        "orders": 44,
        "products": 8,
        "missing_amount_rows": 5,
        "unmatched_rows": 2,
        "amount_lines": 39,
        "gmv": 8060.0,
        "unknown_status": 2,
    }


def test_columns_and_amount(dataset) -> None:
    lines, _ = dataset
    assert "amount" in lines.columns
    assert "created_at" not in lines.columns
    assert lines["amount"].isna().sum() == 5
    assert lines.loc[lines["category"].eq("未匹配"), "order_id"].nunique() == 2


def test_status_counts(dataset) -> None:
    lines, _ = dataset
    counts = lines["status"].value_counts().to_dict()
    assert counts == {"已完成": 44, "已取消": 6, "退款中": 4, "未知": 2}
