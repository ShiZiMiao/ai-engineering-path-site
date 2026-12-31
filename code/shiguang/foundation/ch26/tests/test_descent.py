from __future__ import annotations

import numpy as np
import pytest

from descent import gradient_descent_1d, gradient_descent_2d
from losses import quadratic_1d, quadratic_2d, quadratic_grad_1d, quadratic_grad_2d


def test_gd_1d_converges() -> None:
    trace = gradient_descent_1d(
        quadratic_grad_1d,
        0.0,
        0.10,
        quadratic_1d,
        max_iter=100,
        tol=1e-8,
    )
    assert trace.converged
    assert trace.stop_reason == "gradient"
    assert trace.params[0] == (0.0,)
    assert trace.losses[0] == pytest.approx(9.0)
    assert trace.params[-1][0] == pytest.approx(3.0, abs=1e-6)
    assert trace.losses[-1] == pytest.approx(0.0, abs=1e-10)


def test_gd_1d_slow() -> None:
    trace = gradient_descent_1d(
        quadratic_grad_1d,
        0.0,
        0.01,
        quadratic_1d,
        max_iter=20,
        tol=1e-8,
    )
    assert not trace.converged
    assert trace.stop_reason == "max_iter"
    assert trace.params[-1][0] == pytest.approx(3.0 - 3.0 * 0.98**20, abs=1e-9)


def test_gd_1d_diverges() -> None:
    trace = gradient_descent_1d(
        quadratic_grad_1d,
        0.0,
        1.10,
        quadratic_1d,
        max_iter=100,
        tol=1e-8,
    )
    assert not trace.converged
    assert trace.stop_reason == "diverged"
    assert trace.losses[-1] > 100.0


def test_gd_2d_converges() -> None:
    trace = gradient_descent_2d(
        quadratic_grad_2d,
        [-1.0, -1.0],
        0.05,
        quadratic_2d,
        max_iter=200,
        tol=1e-8,
    )
    assert trace.converged
    assert trace.params[0] == (-1.0, -1.0)
    assert trace.losses[0] == pytest.approx(49.0)
    assert trace.params[-1][0] == pytest.approx(1.0, abs=1e-6)
    assert trace.params[-1][1] == pytest.approx(2.0, abs=1e-6)


def test_invalid_inputs() -> None:
    with pytest.raises(ValueError):
        gradient_descent_1d(quadratic_grad_1d, 0.0, 0.0, quadratic_1d)
    with pytest.raises(ValueError):
        gradient_descent_1d(quadratic_grad_1d, 0.0, 0.1, quadratic_1d, max_iter=-1)
    with pytest.raises(ValueError):
        gradient_descent_2d(quadratic_grad_2d, [0.0], 0.1, quadratic_2d)
    with pytest.raises(ValueError):
        gradient_descent_2d(quadratic_grad_2d, np.array([0.0, 0.0]), 0.1, quadratic_2d, tol=-1.0)
