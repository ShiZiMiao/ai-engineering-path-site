from __future__ import annotations

import numpy as np
import pytest
from cv import cross_validate, kfold_indices, stratified_kfold_indices, time_series_splits


def test_kfold_no_overlap_and_union() -> None:
    splits = kfold_indices(20, k=5, seed=42)
    assert len(splits) == 5
    for train_idx, val_idx in splits:
        assert len(np.intersect1d(train_idx, val_idx)) == 0
        assert len(np.union1d(train_idx, val_idx)) == 20
        assert len(val_idx) == 4


def test_stratified_keeps_positives() -> None:
    y = np.array([1] * 10 + [0] * 10)
    splits = stratified_kfold_indices(y, k=5, seed=42)
    for _, val_idx in splits:
        assert y[val_idx].sum() > 0
        assert y[val_idx].sum() < len(val_idx)


def test_time_series_order() -> None:
    dates = list(range(20))
    splits = time_series_splits(dates, n_splits=4)
    for train_idx, val_idx in splits:
        assert max(dates[i] for i in train_idx) <= min(dates[i] for i in val_idx)
        assert len(val_idx) == 4


def test_cross_validate_mean_std() -> None:
    y = np.array([1.0, 2.0, 3.0, 4.0])
    pred = np.array([1.0, 2.0, 3.0, 5.0])
    splits = [(np.array([0, 1]), np.array([2, 3]))]
    result = cross_validate(y, pred, lambda a, b: float(np.mean(np.abs(a - b))), splits)
    assert result["mean"] == pytest.approx(0.5)
    assert result["std"] == 0.0
