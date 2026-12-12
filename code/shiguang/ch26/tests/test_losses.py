from __future__ import annotations

import numpy as np
import pytest

from losses import (
    mse_1d,
    mse_grad_1d,
    quadratic_1d,
    quadratic_2d,
    quadratic_grad_1d,
    quadratic_grad_2d,
)


def test_quadratic_1d() -> None:
    assert quadratic_1d(1.0) == pytest.approx(4.0)
    assert quadratic_1d(3.0) == pytest.approx(0.0)
    assert quadratic_grad_1d(1.0) == pytest.approx(-4.0)
    assert quadratic_grad_1d(5.0) == pytest.approx(4.0)
    assert quadratic_grad_1d(3.0) == pytest.approx(0.0)


def test_mse_1d() -> None:
    xs = [1.0, 2.0, 3.0]
    ys = [2.2, 3.8, 6.1]
    assert mse_1d(1.0, xs, ys) == pytest.approx(14.29 / 3.0)
    assert mse_grad_1d(1.0, xs, ys) == pytest.approx(-9.4)


def test_mse_invalid_inputs() -> None:
    with pytest.raises(ValueError):
        mse_1d(1.0, [], [])
    with pytest.raises(ValueError):
        mse_1d(1.0, [1.0, 2.0], [1.0])
    with pytest.raises(ValueError):
        mse_grad_1d(1.0, [[1.0]], [1.0])


def test_quadratic_2d() -> None:
    point = np.array([-1.0, -1.0])
    assert quadratic_2d(point) == pytest.approx(49.0)
    assert np.allclose(quadratic_grad_2d(point), [-4.0, -30.0])
    assert quadratic_2d([1.0, 2.0]) == pytest.approx(0.0)


def test_quadratic_2d_invalid_inputs() -> None:
    with pytest.raises(ValueError):
        quadratic_2d([1.0])
    with pytest.raises(ValueError):
        quadratic_2d([1.0, 2.0], curvature=(0.0, 1.0))
