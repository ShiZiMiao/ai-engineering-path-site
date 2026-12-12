"""评估：k 曲线、轮廓系数边界、稳定性。"""

from __future__ import annotations

import numpy as np

from data import generate_users
from evaluate import k_curve, seed_stability, subsample_stability
from features import scaled_matrix


def test_k_curve() -> None:
    df, _truth = generate_users()
    x, _scaler = scaled_matrix(df)
    curve = k_curve(x, ks=range(2, 5), n_init=3)
    assert list(curve["k"]) == [2, 3, 4]
    assert (curve["inertia"] > 0).all()
    assert curve["silhouette"].between(-1, 1).all()
    assert np.isfinite(curve["silhouette"]).all()


def test_seed_stability_identical_seed() -> None:
    df, _truth = generate_users()
    x, _scaler = scaled_matrix(df)
    result = seed_stability(x, 3, seeds=(2032, 2032), n_init=3)
    assert result.mean_ari == 1.0
    assert result.min_ari == 1.0
    assert result.max_ari == 1.0


def test_subsample_stability_range() -> None:
    df, _truth = generate_users()
    x, _scaler = scaled_matrix(df)
    scores = subsample_stability(x, 3, n_boot=2, n_init=2)
    assert scores.shape == (2,)
    assert ((scores >= -1) & (scores <= 1)).all()
