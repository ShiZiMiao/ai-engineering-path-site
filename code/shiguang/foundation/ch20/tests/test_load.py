from __future__ import annotations

from load import describe_orders, load_orders


def test_shape_and_columns() -> None:
    raw = load_orders()
    assert raw.shape == (60, 5)
    assert list(raw.columns) == ["order_id", "item_id", "quantity", "unit_price", "status"]


def test_raw_columns_are_text() -> None:
    raw = load_orders()
    assert all(str(dtype) == "object" for dtype in raw.dtypes)


def test_raw_missing_counts() -> None:
    raw = load_orders()
    assert int(raw["unit_price"].isna().sum()) == 3
    assert int(raw["quantity"].isna().sum()) == 2
    assert int(raw["status"].isna().sum()) == 2


def test_dirty_values_are_present() -> None:
    raw = load_orders()
    assert {" SP006", "SP008 ", " SP004"}.issubset(set(raw["item_id"].dropna()))
    assert {"¥180", "¥40"}.issubset(set(raw["unit_price"].dropna()))
    assert "2件" in set(raw["quantity"].dropna())
    assert raw["status"].dropna().str.endswith(" ").any()
    assert raw["status"].dropna().str.startswith(" ").any()


def test_raw_duplicate_keys() -> None:
    raw = load_orders()
    # 完全重复的键有 2 条；规范化后还会有 2 条“只差空格”的重复。
    assert int(raw.duplicated(subset=["order_id", "item_id"]).sum()) == 2


def test_describe_orders() -> None:
    described = describe_orders(load_orders())
    assert described["rows"] == 60
    assert described["duplicate_keys_raw"] == 2
    assert described["missing"]["unit_price"] == 3
