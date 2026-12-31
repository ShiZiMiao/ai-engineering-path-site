from __future__ import annotations

import numpy as np

import dpo


def test_log_softmax_normalizes() -> None:
    theta = np.asarray([0.2, 0.0, -0.1, 0.1], dtype=float)
    probabilities = np.exp(dpo.log_softmax(theta))
    assert abs(float(np.sum(probabilities)) - 1.0) < 1e-12


def test_dpo_gradient_matches_finite_difference() -> None:
    theta = np.asarray([0.2, 0.0, -0.1, 0.1], dtype=float)
    theta_ref = np.asarray([0.1, 0.0, 0.0, 0.0], dtype=float)
    pairs = ((3, 0),)
    _, analytic = dpo.dpo_loss_and_grad(theta, theta_ref, pairs, beta=0.7)
    numeric = np.zeros_like(theta)
    step = 1e-6
    for index in range(len(theta)):
        plus = theta.copy()
        minus = theta.copy()
        plus[index] += step
        minus[index] -= step
        loss_plus, _ = dpo.dpo_loss_and_grad(plus, theta_ref, pairs, beta=0.7)
        loss_minus, _ = dpo.dpo_loss_and_grad(minus, theta_ref, pairs, beta=0.7)
        numeric[index] = (loss_plus - loss_minus) / (2 * step)
    assert np.allclose(analytic, numeric, atol=1e-6)


def test_dpo_training_increases_chosen_probability() -> None:
    result = dpo.train_dpo(beta=0.1, steps=200, learning_rate=0.1)
    assert result["loss_last"] < result["loss_first"]
    initial = [float(value) for value in result["initial_probs"]]
    final = [float(value) for value in result["final_probs"]]
    assert final[3] > initial[3]
    assert final[0] < initial[0]
    assert float(result["final_kl"]) >= -1e-9
    assert float(result["final_margin"]) > float(result["initial_margin"])
