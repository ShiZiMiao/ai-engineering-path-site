from __future__ import annotations

import pandas as pd
import pytest

from clean import clean_orders, normalize_keys, parse_money, parse_quantity
from load import load_orders


def test_normalize_keys() -> None:
    normalized = normalize_keys(load_orders())
    assert int(normalized.duplicated(subset=["order_id", "item_id"]).sum()) == 4
    assert "sp003" not in set(normalized["item_id"].dropna())
    assert "O0016" in set(normalized["order_id"].dropna())
    assert not normalized["status"].dropna().str.startswith(" ").any()
    assert not normalized["status"].dropna().str.endswith(" ").any()


def test_clean_counts() -> None:
    clean, report = clean_orders(load_orders())
    assert len(clean) == 56
    assert report == {
        "raw_rows": 60,
        "duplicate_rows": 4,
        "clean_rows": 56,
        "missing_price_or_quantity": 5,
        "unknown_status": 2,
    }
    assert int(clean["amount"].isna().sum()) == 5


def test_parse_money() -> None:
    result = parse_money(pd.Series(["¥180", "1,299", "40", None]))
    assert result.iloc[0] == pytest.approx(180.0)
    assert result.iloc[1] == pytest.approx(1299.0)
    assert result.iloc[2] == pytest.approx(40.0)
    assert pd.isna(result.iloc[3])


def test_parse_quantity() -> None:
    result = parse_quantity(pd.Series(["2件", "3", None]))
    assert result.iloc[0] == pytest.approx(2.0)
    assert result.iloc[1] == pytest.approx(3.0)
    assert pd.isna(result.iloc[2])


def test_status_unknown_is_not_merged() -> None:
    clean, _ = clean_orders(load_orders())
    assert set(clean["status"]) == {"已完成", "已取消", "退款中", "未知"}
    unknown = clean[clean["status"] == "未知"]
    assert len(unknown) == 2
    assert unknown["amount"].notna().all()


def test_missing_rows_are_kept() -> None:
    clean, _ = clean_orders(load_orders())
    missing_amount = clean[clean["amount"].isna()]
    assert len(missing_amount) == 5
    assert missing_amount["status"].eq("已完成").all()
