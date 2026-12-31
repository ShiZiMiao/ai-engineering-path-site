from __future__ import annotations

import math

import numpy as np
import pytest
from data import demo_regression, demo_table
from metrics import (
    accuracy,
    average_precision,
    brier_score,
    confusion_counts,
    f1,
    mae,
    mape,
    mse,
    precision,
    r2,
    recall,
    reliability_curve,
    rmse,
    roc_auc_score,
)


def test_confusion_counts_demo() -> None:
    demo = demo_table()
    pred = (demo["score"].to_numpy() >= 0.5).astype(int)
    assert confusion_counts(demo["y"], pred) == {"tp": 2, "fp": 1, "tn": 4, "fn": 1}


def test_classification_metrics_demo() -> None:
    demo = demo_table()
    y = demo["y"].to_numpy(dtype=int)
    pred = (demo["score"].to_numpy() >= 0.5).astype(int)
    assert accuracy(y, pred) == pytest.approx(0.75)
    assert precision(y, pred) == pytest.approx(2 / 3)
    assert recall(y, pred) == pytest.approx(2 / 3)
    assert f1(y, pred) == pytest.approx(2 / 3)


def test_zero_division_returns_zero() -> None:
    y = np.array([0, 0])
    pred = np.array([1, 1])
    assert precision(y, pred) == 0.0
    assert recall(y, pred) == 0.0
    assert f1(y, pred) == 0.0


def test_roc_auc_demo() -> None:
    demo = demo_table()
    assert roc_auc_score(demo["y"], demo["score"]) == pytest.approx(14 / 15)


def test_average_precision_demo() -> None:
    demo = demo_table()
    assert average_precision(demo["y"], demo["score"]) == pytest.approx(11 / 12)


def test_regression_metrics_demo() -> None:
    y, pred = demo_regression()
    assert mae(y, pred) == pytest.approx(17.5)
    assert mse(y, pred) == pytest.approx(375.0)
    assert rmse(y, pred) == pytest.approx(math.sqrt(375.0))
    assert r2(y, pred) == pytest.approx(0.97)
    assert mape(y, pred) == pytest.approx(7.5)


def test_mape_zero_raises() -> None:
    with pytest.raises(ValueError):
        mape(np.array([0.0, 1.0]), np.array([1.0, 1.0]))


def test_brier_and_reliability() -> None:
    y = np.array([0, 1, 1, 0])
    probs = np.array([0.1, 0.8, 0.7, 0.2])
    assert brier_score(y, probs) == pytest.approx((0.01 + 0.04 + 0.09 + 0.04) / 4)
    curve = reliability_curve(y, probs, n_bins=2)
    assert sum(count for _, _, count in curve) == 4
