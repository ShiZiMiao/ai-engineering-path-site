from __future__ import annotations

import numpy as np

from features import FEATURE_NAMES
from preferences import generate_pairs
from reward_model import bt_loss_and_grad, train_reward


def test_bt_gradient_matches_finite_difference() -> None:
    weights = np.asarray([0.1, -0.2, 0.3, 0.0, 0.5, -0.1], dtype=float)
    features_chosen = np.asarray([1.0, 1.2, 0.7, 1.0, 0.8, 0.5], dtype=float)
    features_rejected = np.asarray([1.0, 0.4, 0.3, 0.0, 0.4, 0.25], dtype=float)
    _, analytic = bt_loss_and_grad(weights, features_chosen, features_rejected, l2=0.01)
    numeric = np.zeros_like(weights)
    step = 1e-6
    for index in range(len(weights)):
        plus = weights.copy()
        minus = weights.copy()
        plus[index] += step
        minus[index] -= step
        loss_plus, _ = bt_loss_and_grad(plus, features_chosen, features_rejected, l2=0.01)
        loss_minus, _ = bt_loss_and_grad(minus, features_chosen, features_rejected, l2=0.01)
        numeric[index] = (loss_plus - loss_minus) / (2 * step)
    assert np.allclose(analytic, numeric, atol=1e-5)


def test_reward_model_learns_and_reports_metrics() -> None:
    _, pairs = generate_pairs(120, gen_seed=2061, split_seed=2062, label_noise=0.08)
    weights, metrics = train_reward(pairs, epochs=400, learning_rate=0.2, l2=0.001)
    assert len(weights) == len(FEATURE_NAMES)
    assert np.all(np.isfinite(weights))
    assert metrics["loss_last"] < metrics["loss_first"]
    train = metrics["train"]
    assert train["n"] > 0
    assert train["accuracy"] is not None
    assert train["accuracy"] > 0.6
