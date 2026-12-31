"""数据不变量：600 行、7 特征、12 注入、3 正常极端。"""

from __future__ import annotations

from data import (
    FEATURE_COLUMNS,
    N_INJECTED,
    N_NORMAL_EXTREME,
    N_USERS,
    demo_kmeans,
    generate_users,
)


def test_shape_and_columns() -> None:
    df, truth = generate_users()
    assert len(df) == N_USERS
    assert list(df.columns) == ["user_id", *FEATURE_COLUMNS]
    assert len(truth) == N_USERS
    assert df["user_id"].is_unique


def test_no_missing_and_ranges() -> None:
    df, _truth = generate_users()
    assert not df.isna().any().any()
    assert df["orders_90d"].between(0, 200).all()
    assert df["gmv_90d"].between(0, 40000).all()
    assert df["views_90d"].between(0, 800).all()
    assert df["active_days_90d"].between(0, 90).all()
    assert df["days_since_last_active"].between(0, 180).all()
    assert df["return_rate"].between(0, 1).all()
    assert df["category_count"].between(0, 4).all()


def test_zero_order_return_rate() -> None:
    df, _truth = generate_users()
    zero = df["orders_90d"] == 0
    assert (df.loc[zero, "return_rate"] == 0).all()


def test_injected_and_normal_extremes() -> None:
    _df, truth = generate_users()
    assert int(truth["is_injected_outlier"].sum()) == N_INJECTED
    assert int(truth["is_normal_extreme"].sum()) == N_NORMAL_EXTREME
    assert not truth.loc[truth["is_injected_outlier"], "outlier_type"].eq("none").any()


def test_demo_table() -> None:
    demo = demo_kmeans()
    assert demo.points.shape == (6, 2)
    assert demo.centers_init.shape == (2, 2)
