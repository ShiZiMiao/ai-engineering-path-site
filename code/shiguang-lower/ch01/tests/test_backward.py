from __future__ import annotations

import numpy as np
import pytest
from data import xor_data
from nn_numpy import backward, forward, grad_check, hand_params, init_params


def test_grad_check_single_point() -> None:
    x, y = xor_data()
    report = grad_check(hand_params(), x[[1]], y[[1]])
    assert max(report.values()) < 1e-6


def test_grad_check_all_points() -> None:
    x, y = xor_data()
    report = grad_check(hand_params(), x, y)
    assert max(report.values()) < 1e-6


def test_zero_init_hidden_gradients_are_zero() -> None:
    x, y = xor_data()
    params = init_params(zero=True)
    _, cache = forward(params, x)
    grads = backward(params, cache, y)
    assert np.allclose(grads["W1"], 0.0)
    assert np.allclose(grads["b1"], 0.0)
    assert grads["W2"].shape == (2, 1)
    assert grads["W2"][0, 0] == pytest.approx(grads["W2"][1, 0])
