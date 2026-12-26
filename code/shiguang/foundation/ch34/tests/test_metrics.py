"""指标：手算值、容量约束、AP 与边界。"""

from __future__ import annotations

import math

import pytest

from metrics import (
    average_precision,
    confusion_counts,
    f1,
    mae,
    mape,
    p95_abs_error,
    precision,
    recall,
    recall_at_capacity,
    rmse,
)


def test_regression_metrics_hand_values() -> None:
    actual = [100, 120, 80, 200, 150, 90, 110, 130]
    predicted = [110, 115, 70, 210, 140, 95, 110, 125]
    assert mae(actual, predicted) == pytest.approx(6.875)
    assert rmse(actual, predicted) == pytest.approx(7.7055175, abs=1e-4)
    assert mape(actual, predicted) == pytest.approx(5.9669, abs=1e-4)
    assert p95_abs_error(actual, predicted) == pytest.approx(10.0)


def test_mape_skips_zero() -> None:
    assert mape([0, 100], [10, 90]) == pytest.approx(10.0)


def test_classification_metrics_hand_values() -> None:
    y = [1, 1, 0, 0, 0, 0, 0, 0]
    pred = [1, 1, 1, 0, 0, 0, 0, 0]
    assert confusion_counts(y, pred) == (2, 1, 5, 0)
    assert precision(y, pred) == pytest.approx(2 / 3)
    assert recall(y, pred) == pytest.approx(1.0)
    assert f1(y, pred) == pytest.approx(0.8)


def test_recall_at_capacity() -> None:
    y = [1, 1, 0, 0, 0, 0, 0, 0]
    scores = [0.90, 0.70, 0.60, 0.40, 0.35, 0.30, 0.20, 0.10]
    one = recall_at_capacity(y, scores, capacity=1)
    assert one["tp"] == 1
    assert one["recall"] == pytest.approx(0.5)
    three = recall_at_capacity(y, scores, capacity=3)
    assert three["tp"] == 2 and three["fp"] == 1
    assert three["recall"] == pytest.approx(1.0)
    assert three["precision"] == pytest.approx(2 / 3)
    empty = recall_at_capacity(y, scores, capacity=0)
    assert empty["capacity"] == 0
    assert math.isnan(float(empty["recall"]))


def test_average_precision() -> None:
    y = [1, 1, 0, 0, 0, 0, 0, 0]
    scores = [0.90, 0.70, 0.60, 0.40, 0.35, 0.30, 0.20, 0.10]
    assert average_precision(y, scores) == pytest.approx(1.0)


def test_length_mismatch() -> None:
    with pytest.raises(ValueError):
        mae([1, 2], [1])
    with pytest.raises(ValueError):
        recall_at_capacity([1, 0], [0.5], capacity=1)


def test_chapter_demo_values() -> None:
    """正文 `python main.py metrics` 的 8 个样本小表；防止预期输出再次漂移。"""
    y = [1, 1, 0, 0, 1, 0, 0, 0]
    scores = [0.90, 0.70, 0.60, 0.40, 0.35, 0.30, 0.20, 0.10]
    pred = [int(score >= 0.50) for score in scores]
    assert precision(y, pred) == pytest.approx(2 / 3)
    assert recall(y, pred) == pytest.approx(2 / 3)
    assert f1(y, pred) == pytest.approx(2 / 3)
    assert average_precision(y, scores) == pytest.approx(0.8666667, abs=1e-6)
    at_capacity = recall_at_capacity(y, scores, capacity=3)
    assert at_capacity["tp"] == 2 and at_capacity["fp"] == 1
    assert at_capacity["recall"] == pytest.approx(2 / 3)
