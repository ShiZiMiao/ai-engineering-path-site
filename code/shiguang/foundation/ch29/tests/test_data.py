from __future__ import annotations

import pandas as pd
from data import DEEP_DISCOUNT_RATIO, demo_table, make_dataset, make_listings


def test_shape_and_ids() -> None:
    df = make_listings()
    assert len(df) == 360
    assert df["listing_id"].nunique() == 360
    assert df["listing_id"].min() == "E0001"
    assert df["listing_id"].max() == "E0360"


def test_columns_and_no_missing() -> None:
    df = make_listings()
    assert list(df.columns) == [
        "listing_id",
        "listed_price",
        "sold_price",
        "condition",
        "usage_months",
        "switch_type",
        "has_box",
        "title",
        "listed_at",
    ]
    assert not df.isna().any().any()


def test_label_is_derived() -> None:
    df = make_dataset()
    expected = (df["sold_price"] / df["listed_price"] < DEEP_DISCOUNT_RATIO).astype(int)
    pd.testing.assert_series_equal(df["is_deep_discount"], expected, check_names=False)


def test_positive_rate_sane() -> None:
    df = make_dataset()
    rate = float(df["is_deep_discount"].mean())
    assert 0.05 <= rate <= 0.50


def test_reproducible() -> None:
    a = make_listings()
    b = make_listings()
    pd.testing.assert_frame_equal(a, b)


def test_demo_table_shape() -> None:
    demo = demo_table()
    assert len(demo) == 8
    assert set(demo["y"].unique()) == {0, 1}
    assert int(demo["y"].sum()) == 3
