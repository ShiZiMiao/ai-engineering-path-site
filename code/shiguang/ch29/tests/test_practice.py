from __future__ import annotations

import numpy as np
import practice
import pytest


@pytest.mark.skip(reason="练习默认 skip；填完 TODO 后去掉")
def test_todo_1_confusion_counts() -> None:
    y = [1, 1, 1, 0, 0, 0, 0, 0]
    pred = [1, 1, 0, 1, 0, 0, 0, 0]
    assert practice.confusion_counts(y, pred) == {"tp": 2, "fp": 1, "tn": 4, "fn": 1}


@pytest.mark.skip(reason="练习默认 skip；填完 TODO 后去掉")
def test_todo_2_precision_recall_f1() -> None:
    y = [1, 1, 1, 0, 0, 0, 0, 0]
    pred = [1, 1, 0, 1, 0, 0, 0, 0]
    p, r, f = practice.precision_recall_f1(y, pred)
    assert p == pytest.approx(2 / 3)
    assert r == pytest.approx(2 / 3)
    assert f == pytest.approx(2 / 3)


@pytest.mark.skip(reason="练习默认 skip；填完 TODO 后去掉")
def test_todo_3_roc_points() -> None:
    y = [1, 1, 1, 0, 0, 0, 0, 0]
    scores = [0.90, 0.80, 0.40, 0.70, 0.30, 0.20, 0.10, 0.05]
    fpr, tpr = practice.roc_points(y, scores)
    assert np.allclose(fpr, [0, 0, 0, 0.2, 0.2, 0.4, 0.6, 0.8, 1.0])
    assert np.allclose(tpr, [0, 1 / 3, 2 / 3, 2 / 3, 1, 1, 1, 1, 1])


@pytest.mark.skip(reason="练习默认 skip；填完 TODO 后去掉")
def test_todo_4_regression_metrics() -> None:
    y = np.array([100.0, 200.0, 300.0, 400.0])
    pred = np.array([110.0, 190.0, 330.0, 380.0])
    result = practice.regression_metrics(y, pred)
    assert result["mae"] == pytest.approx(17.5)
    assert result["mse"] == pytest.approx(375.0)
    assert result["rmse"] == pytest.approx(np.sqrt(375.0))
    assert result["r2"] == pytest.approx(0.97)
    assert result["mape"] == pytest.approx(7.5)


@pytest.mark.skip(reason="练习默认 skip；填完 TODO 后去掉")
def test_todo_5_kfold_indices() -> None:
    splits = practice.kfold_indices(10, k=5, seed=42)
    assert len(splits) == 5
    for train_idx, val_idx in splits:
        assert len(val_idx) == 2
        assert len(np.intersect1d(train_idx, val_idx)) == 0
        assert len(np.union1d(train_idx, val_idx)) == 10


@pytest.mark.skip(reason="练习默认 skip；填完 TODO 后去掉")
def test_todo_6_threshold_by_cost() -> None:
    y = [1, 1, 1, 0, 0, 0, 0, 0]
    scores = [0.90, 0.80, 0.40, 0.70, 0.30, 0.20, 0.10, 0.05]
    best = practice.threshold_by_cost(y, scores, cost_fn=10.0, cost_fp=1.0)
    assert best["threshold"] == pytest.approx(0.4)
    assert best["cost"] == pytest.approx(0.125)
    assert best["tp"] == 3 and best["fp"] == 1 and best["fn"] == 0 and best["tn"] == 4


@pytest.mark.skip(reason="L3 练习默认 skip；填完 TODO 后去掉")
def test_l3_todo_7_reliability_curve() -> None:
    y = [0, 1, 1, 0]
    probs = [0.1, 0.8, 0.7, 0.2]
    curve = practice.reliability_curve(y, probs, n_bins=2)
    assert sum(count for _, _, count in curve) == 4
    assert curve[0][1] == pytest.approx(0.0)
    assert curve[-1][1] == pytest.approx(1.0)


@pytest.mark.skip(reason="L3 练习默认 skip；填完 TODO 后去掉")
def test_l3_todo_8_bootstrap_ci() -> None:
    values = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
    low, high = practice.bootstrap_ci(values, np.mean, n_boot=200, seed=42)
    assert low <= 3.0 <= high
    assert low < high


@pytest.mark.skip(reason="L3 练习默认 skip；填完 TODO 后去掉")
def test_l3_todo_9_macro_micro_scores() -> None:
    y = [0, 1, 2, 0, 1, 2]
    pred = [0, 2, 2, 0, 1, 1]
    scores = practice.macro_micro_scores(y, pred)
    assert set(scores) == {
        "macro_precision",
        "macro_recall",
        "macro_f1",
        "micro_precision",
        "micro_recall",
        "micro_f1",
    }
    assert all(0.0 <= value <= 1.0 for value in scores.values())
