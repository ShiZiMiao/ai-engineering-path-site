from __future__ import annotations

import numpy as np
from tuning import (
    grid_search_logistic,
    random_search_logistic,
    search_summary,
    time_cv,
)


def test_time_cv_is_ordered_and_disjoint() -> None:
    x = np.arange(40).reshape(-1, 1)
    splits = list(time_cv(4).split(x))
    assert len(splits) == 4
    for train_idx, val_idx in splits:
        assert len(np.intersect1d(train_idx, val_idx)) == 0
        assert max(train_idx) < min(val_idx)


def test_grid_search_returns_valid_params() -> None:
    rng = np.random.default_rng(3)
    x = rng.normal(size=(40, 3))
    y = np.tile([0, 1], 20)
    search = grid_search_logistic(x, y, n_splits=4)
    assert "model__C" in search.best_params_
    assert "model__class_weight" in search.best_params_
    assert 0.0 <= float(search.best_score_) <= 1.0
    summary = search_summary(search)
    assert set(summary) == {"best_params", "cv_mean", "cv_std", "best_estimator"}


def test_random_search_returns_valid_params() -> None:
    rng = np.random.default_rng(4)
    x = rng.normal(size=(40, 3))
    y = np.tile([0, 1], 20)
    search = random_search_logistic(x, y, n_iter=4, n_splits=4)
    assert "model__C" in search.best_params_
    assert "model__class_weight" in search.best_params_
    assert 0.0 <= float(search.best_score_) <= 1.0
