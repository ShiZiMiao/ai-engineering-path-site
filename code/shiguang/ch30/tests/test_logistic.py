from __future__ import annotations

import numpy as np
import pytest
from features import add_constant
from logistic import (
    cross_entropy,
    logistic_gradient,
    predict,
    predict_proba,
    sigmoid,
    train_logistic,
)


def test_sigmoid_properties() -> None:
    assert sigmoid(np.array([0.0]))[0] == pytest.approx(0.5)
    values = sigmoid(np.array([-1000.0, -1.0, 0.0, 1.0, 1000.0]))
    assert np.all(np.isfinite(values))
    assert np.all((values >= 0.0) & (values <= 1.0))
    assert values[1] < values[2] < values[3]


def test_cross_entropy_known() -> None:
    y = np.array([0.0, 0.0, 1.0])
    p = sigmoid(np.array([-1.0, 0.0, 1.0]))
    assert cross_entropy(y, p) == pytest.approx(0.4399, abs=1e-3)
    assert cross_entropy(np.array([1.0]), np.array([1.0])) == pytest.approx(0.0, abs=1e-12)


def test_logistic_gradient_matches_numeric() -> None:
    rng = np.random.default_rng(2)
    x = rng.normal(size=(30, 4))
    y = (rng.random(30) < 0.4).astype(float)
    xb = add_constant(x)
    w = rng.normal(size=xb.shape[1])
    analytic = logistic_gradient(xb, y, w)
    numeric = np.zeros_like(w)
    eps = 1e-6
    for i in range(len(w)):
        wp = w.copy()
        wm = w.copy()
        wp[i] += eps
        wm[i] -= eps
        numeric[i] = (cross_entropy(y, sigmoid(xb @ wp)) - cross_entropy(y, sigmoid(xb @ wm))) / (
            2 * eps
        )
    assert np.allclose(analytic, numeric, rtol=1e-4, atol=1e-5)


def test_logistic_separates_simple_data() -> None:
    x = np.array([[-2.0], [-1.0], [1.0], [2.0]])
    y = np.array([0, 0, 1, 1])
    model = train_logistic(x, y, lr=0.1, n_iter=5000)
    assert np.all(predict(model, x) == y)
    proba = predict_proba(model, x)
    assert np.all((proba >= 0.0) & (proba <= 1.0))
