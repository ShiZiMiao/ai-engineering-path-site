"""特征契约：列数、泄漏红线、无 NaN、T2 价差指示。"""

from __future__ import annotations

import numpy as np
import pytest

from baseline import fit_price_baseline, prepare
from data import load_data
from features import T1_FEATURES, T2_FEATURES, build_matrix, fit_stats


@pytest.fixture(scope="module")
def matrices():
    _raw, splits = load_data()
    baseline = fit_price_baseline(splits.train)
    train_ref = baseline.predict(prepare(splits.train))
    val_ref = baseline.predict(prepare(splits.val))
    train_sold = splits.train[splits.train["sold_price"].notna()].reset_index(drop=True)
    val_sold = splits.val[splits.val["sold_price"].notna()].reset_index(drop=True)
    stats_t1 = fit_stats(train_sold, "t1")
    stats_t2 = fit_stats(splits.train, "t2", train_ref)
    return {
        "train_sold": train_sold,
        "val_sold": val_sold,
        "train": splits.train,
        "val": splits.val,
        "stats_t1": stats_t1,
        "stats_t2": stats_t2,
        "train_ref": train_ref,
        "val_ref": val_ref,
    }


def test_feature_counts() -> None:
    assert len(T1_FEATURES) == 27
    assert len(T2_FEATURES) == 39


def test_t1_uses_no_price_or_label(matrices) -> None:
    x = build_matrix(matrices["train_sold"], "t1", matrices["stats_t1"])
    forbidden = ("listed_price", "sold_price", "sold_at", "risk_label", "listing_id", "seller_id")
    assert not [name for name in x.columns if any(token in name for token in forbidden)]


def test_t2_uses_no_label(matrices) -> None:
    x = build_matrix(matrices["train"], "t2", matrices["stats_t2"], matrices["train_ref"])
    forbidden = ("sold_price", "sold_at", "risk_label", "listing_id", "seller_id")
    assert not [name for name in x.columns if any(token in name for token in forbidden)]


def test_no_nan_and_shape(matrices) -> None:
    x1 = build_matrix(matrices["train_sold"], "t1", matrices["stats_t1"])
    x2 = build_matrix(matrices["val_sold"], "t1", matrices["stats_t1"])
    x3 = build_matrix(matrices["train"], "t2", matrices["stats_t2"], matrices["train_ref"])
    x4 = build_matrix(matrices["val"], "t2", matrices["stats_t2"], matrices["val_ref"])
    assert x1.shape[1] == len(T1_FEATURES)
    assert x2.shape[1] == len(T1_FEATURES)
    assert x3.shape[1] == len(T2_FEATURES)
    assert x4.shape[1] == len(T2_FEATURES)
    for frame in (x1, x2, x3, x4):
        assert not np.isnan(frame.to_numpy(dtype=float)).any()


def test_one_hot_sums_to_one(matrices) -> None:
    x = build_matrix(matrices["train"], "t2", matrices["stats_t2"], matrices["train_ref"])
    category = [name for name in x.columns if name.startswith("category_")]
    model = [name for name in x.columns if name.startswith("model_")]
    assert np.allclose(x[category].sum(axis=1), 1.0)
    assert np.allclose(x[model].sum(axis=1), 1.0)


def test_t2_gap_indicators(matrices) -> None:
    x = build_matrix(matrices["train"], "t2", matrices["stats_t2"], matrices["train_ref"])
    assert x["price_missing"].sum() > 0
    assert x["price_invalid"].sum() > 0
    assert x["price_gap_ratio"].between(0, 3).all()


def test_t2_requires_reference(matrices) -> None:
    with pytest.raises(ValueError):
        build_matrix(matrices["train"], "t2", matrices["stats_t2"])


def test_stats_are_finite(matrices) -> None:
    for stats in (matrices["stats_t1"], matrices["stats_t2"]):
        values = [
            stats.usage_median,
            stats.gap_median,
            stats.seller_tenure_median,
            stats.seller_hist_median,
        ]
        assert np.isfinite(values).all()
