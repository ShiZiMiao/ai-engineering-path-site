from __future__ import annotations

import numpy as np
import pytest
from data import demo_linear, demo_logistic, load_data, make_dataset
from features import RAW_FEATURES, add_constant, design_matrix


def test_sample_facts() -> None:
    df = make_dataset()
    assert len(df) == 360
    assert df["listing_id"].nunique() == 360
    assert df["listing_id"].min() == "E0001"
    assert df["listing_id"].max() == "E0360"
    assert df["listed_at"].min() == "2024-01-01"
    assert df["listed_at"].max() == "2025-06-30"
    assert int(df["is_deep_discount"].sum()) == 100
    assert df["is_deep_discount"].mean() == pytest.approx(100 / 360)


def test_split_sizes() -> None:
    _, train, val, test = load_data()
    assert (len(train), len(val), len(test)) == (216, 72, 72)


def test_design_matrix() -> None:
    df = make_dataset()
    x = design_matrix(df)
    assert list(x.columns) == RAW_FEATURES
    assert x.shape == (360, 9)
    assert not x.isna().any().any()
    assert add_constant(x.to_numpy()).shape == (360, 10)


def test_demo_tables() -> None:
    linear = demo_linear()
    assert linear["y"].tolist() == [3.0, 5.0, 8.0]
    logistic = demo_logistic()
    assert logistic["z"].tolist() == [-1.0, 0.0, 1.0]
    assert logistic["y"].tolist() == [0.0, 0.0, 1.0]
    assert np.isfinite(linear.to_numpy()).all()
