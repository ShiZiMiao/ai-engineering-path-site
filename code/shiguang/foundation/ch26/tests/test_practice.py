from __future__ import annotations

import numpy as np
import pytest

from practice import (
    check_gradient,
    gradient_descent_1d,
    gradient_descent_2d,
    learning_rate_sweep,
    mse_grad_1d,
    numerical_derivative,
    pricing_optimal_k,
    quadratic_grad_1d,
)


@pytest.mark.skip(reason="TODO: 填完 numerical_derivative 后去掉 skip")
def test_numerical_derivative() -> None:
    assert numerical_derivative(lambda k: k**2, 3.0) == pytest.approx(6.0, abs=1e-6)


@pytest.mark.skip(reason="TODO: 填完 quadratic_grad_1d 后去掉 skip")
def test_quadratic_grad_1d() -> None:
    assert quadratic_grad_1d(1.0) == pytest.approx(-4.0)
    assert quadratic_grad_1d(5.0) == pytest.approx(4.0)


@pytest.mark.skip(reason="TODO: 填完 mse_grad_1d 后去掉 skip")
def test_mse_grad_1d() -> None:
    assert mse_grad_1d(1.0, [1.0, 2.0, 3.0], [2.2, 3.8, 6.1]) == pytest.approx(-9.4)


@pytest.mark.skip(reason="TODO: 填完 gradient_descent_1d 后去掉 skip")
def test_gradient_descent_1d() -> None:
    trace = gradient_descent_1d(
        quadratic_grad_1d,
        0.0,
        0.1,
        lambda k: (k - 3.0) ** 2,
        max_iter=100,
    )
    assert trace.converged
    assert trace.params[-1][0] == pytest.approx(3.0, abs=1e-6)


@pytest.mark.skip(reason="TODO: 填完 gradient_descent_2d 后去掉 skip")
def test_gradient_descent_2d() -> None:
    trace = gradient_descent_2d(
        lambda p: np.array([2.0 * (p[0] - 1.0), 10.0 * (p[1] - 2.0)]),
        [-1.0, -1.0],
        0.05,
        lambda p: (p[0] - 1.0) ** 2 + 5.0 * (p[1] - 2.0) ** 2,
        max_iter=200,
    )
    assert trace.converged
    assert trace.params[-1][0] == pytest.approx(1.0, abs=1e-6)
    assert trace.params[-1][1] == pytest.approx(2.0, abs=1e-6)


@pytest.mark.skip(reason="TODO: 填完 check_gradient 后去掉 skip")
def test_check_gradient() -> None:
    assert check_gradient([1.0, 2.0], [1.0, 2.0])
    assert not check_gradient([1.0], [1.1], tolerance=1e-4)


@pytest.mark.skip(reason="TODO: 填完 learning_rate_sweep 后去掉 skip")
def test_learning_rate_sweep() -> None:
    results = learning_rate_sweep(0.0, [0.1, 1.1], steps=20)
    assert len(results) == 2
    assert results[0][0] == pytest.approx(0.1)
    assert results[0][1] < 1.0
    assert results[1][1] > 1.0


@pytest.mark.skip(reason="TODO: 填完 pricing_optimal_k 后去掉 skip")
def test_pricing_optimal_k() -> None:
    assert pricing_optimal_k() == pytest.approx(280.0 / 260.0)
