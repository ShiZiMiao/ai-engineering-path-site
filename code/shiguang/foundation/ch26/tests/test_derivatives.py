from __future__ import annotations

import numpy as np
import pytest

from derivatives import check_gradient, max_abs_error, numerical_derivative, numerical_gradient
from losses import mse_1d, mse_grad_1d, quadratic_1d, quadratic_2d, quadratic_grad_2d


def test_numerical_derivative() -> None:
    assert numerical_derivative(lambda k: k**2, 3.0) == pytest.approx(6.0, abs=1e-6)
    assert numerical_derivative(quadratic_1d, 1.0) == pytest.approx(-4.0, abs=1e-6)


def test_numerical_gradient() -> None:
    point = np.array([-1.0, -1.0])
    numeric = numerical_gradient(quadratic_2d, point)
    assert np.allclose(numeric, quadratic_grad_2d(point), atol=1e-5)


def test_mse_gradient_check() -> None:
    xs = [1.0, 2.0, 3.0]
    ys = [2.2, 3.8, 6.1]
    analytic = mse_grad_1d(1.0, xs, ys)
    numeric = numerical_derivative(lambda k: mse_1d(k, xs, ys), 1.0)
    assert check_gradient([analytic], [numeric])
    assert max_abs_error([analytic], [numeric]) < 1e-4


def test_check_gradient_false() -> None:
    assert not check_gradient([1.0], [1.1], tolerance=1e-4)
    with pytest.raises(ValueError):
        check_gradient([1.0], [1.0], tolerance=-1.0)


def test_invalid_step() -> None:
    with pytest.raises(ValueError):
        numerical_derivative(lambda k: k**2, 1.0, h=0.0)
    with pytest.raises(ValueError):
        numerical_gradient(quadratic_2d, [1.0, 2.0], h=-1.0)
