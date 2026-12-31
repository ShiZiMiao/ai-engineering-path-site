from __future__ import annotations

import numpy as np
import pytest
from fit import design_matrix, fit_lstsq, minmax_apply, minmax_fit, mse, predict


def test_mse() -> None:
    target = np.array([1.0, 2.0, 3.0])
    prediction = np.array([1.0, 2.0, 3.0])
    assert mse(target, prediction) == 0.0
    assert mse(target, np.array([2.0, 2.0, 2.0])) == pytest.approx(2.0 / 3.0)


def test_design_matrix() -> None:
    x = np.array([0.0, 0.5, 1.0])
    matrix = design_matrix(x, 2)
    assert matrix.shape == (3, 3)
    assert np.allclose(matrix[:, 0], 1.0)
    assert np.allclose(matrix[:, 1], x)
    assert np.allclose(matrix[:, 2], x**2)


def test_fit_perfect_line() -> None:
    x = np.array([0.0, 1.0, 2.0, 3.0])
    y = 1.0 + 2.0 * x
    weights = fit_lstsq(design_matrix(x, 1), y)
    assert np.allclose(weights, [1.0, 2.0])
    assert mse(y, predict(design_matrix(x, 1), weights)) < 1e-12


def test_minmax_fit_and_apply() -> None:
    low, high = minmax_fit(np.array([2.0, 4.0, 6.0]))
    assert (low, high) == (2.0, 6.0)
    scaled = minmax_apply(np.array([2.0, 4.0, 6.0]), low, high)
    assert np.allclose(scaled, [0.0, 0.5, 1.0])


def test_invalid_shapes() -> None:
    with pytest.raises(ValueError):
        design_matrix(np.array([[1.0, 2.0]]), 1)
    with pytest.raises(ValueError):
        fit_lstsq(np.array([1.0, 2.0]), np.array([1.0, 2.0]))
    with pytest.raises(ValueError):
        mse(np.array([1.0, 2.0]), np.array([1.0]))
    with pytest.raises(ValueError):
        minmax_fit(np.array([1.0, 1.0]))
