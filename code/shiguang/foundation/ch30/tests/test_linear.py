from __future__ import annotations

import numpy as np
import pytest
from features import add_constant
from linear import closed_form, mse, mse_gradient, predict_linear, train_linear


def test_mse_known() -> None:
    y = np.array([3.0, 5.0, 8.0])
    pred = np.array([3.0, 5.0, 7.0])
    assert mse(y, pred) == pytest.approx(1 / 3)


def test_mse_gradient_matches_numeric() -> None:
    rng = np.random.default_rng(1)
    x = rng.normal(size=(30, 4))
    y = rng.normal(size=30)
    xb = add_constant(x)
    w = rng.normal(size=xb.shape[1])
    analytic = mse_gradient(xb, y, w)
    numeric = np.zeros_like(w)
    eps = 1e-6
    for i in range(len(w)):
        wp = w.copy()
        wm = w.copy()
        wp[i] += eps
        wm[i] -= eps
        numeric[i] = (mse(y, xb @ wp) - mse(y, xb @ wm)) / (2 * eps)
    assert np.allclose(analytic, numeric, rtol=1e-5, atol=1e-6)


def test_linear_fits_perfect_line() -> None:
    x = np.array([[1.0], [2.0], [3.0]])
    y = np.array([3.0, 5.0, 7.0])
    model = train_linear(x, y, lr=0.1, n_iter=3000)
    pred = predict_linear(model, x)
    assert np.allclose(pred, y, atol=1e-2)
    assert model.losses[-1] <= model.losses[0]


def test_mse_gradient_direction_matches_chapter() -> None:
    """正文表 30.1 的负梯度；不 skip，防止练习测试再写反。"""
    x = np.array([[1.0], [2.0], [3.0]])
    y = np.array([3.0, 5.0, 8.0])
    xb = add_constant(x)
    grad = mse_gradient(xb, y, np.array([1.0, 2.0]))
    assert grad[0] == pytest.approx(-2.0 / 3.0)
    assert grad[1] == pytest.approx(-2.0)


def test_closed_form_matches_line() -> None:
    x = np.array([[1.0], [2.0], [3.0]])
    y = np.array([3.0, 5.0, 7.0])
    weights = closed_form(x, y)
    assert np.allclose(weights, [1.0, 2.0], atol=1e-8)
