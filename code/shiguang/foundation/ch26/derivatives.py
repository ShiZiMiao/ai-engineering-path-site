"""数值导数与梯度检查：中心差分。"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np
from numpy.typing import ArrayLike

ScalarFunction = Callable[[float], float]
VectorFunction = Callable[[np.ndarray], float]


def _check_step(h: float) -> None:
    if not np.isfinite(h) or h <= 0:
        raise ValueError("h must be a positive finite number")


def numerical_derivative(f: ScalarFunction, x: float, h: float = 1e-5) -> float:
    """中心差分 (f(x+h) - f(x-h)) / (2h)。"""
    _check_step(h)
    return float((f(x + h) - f(x - h)) / (2.0 * h))


def numerical_gradient(f: VectorFunction, x: ArrayLike, h: float = 1e-5) -> np.ndarray:
    """对每个分量做中心差分，返回梯度向量。"""
    _check_step(h)
    point = np.asarray(x, dtype=float)
    if point.ndim != 1:
        raise ValueError("x must be 1-D")
    if point.size == 0:
        raise ValueError("x must not be empty")
    if not np.all(np.isfinite(point)):
        raise ValueError("x must be finite")
    gradient = np.zeros_like(point)
    for index in range(point.size):
        step = np.zeros_like(point)
        step[index] = h
        gradient[index] = (f(point + step) - f(point - step)) / (2.0 * h)
    return gradient


def max_abs_error(analytic: ArrayLike, numerical: ArrayLike) -> float:
    """解析值与数值值的最大绝对误差。"""
    left = np.asarray(analytic, dtype=float)
    right = np.asarray(numerical, dtype=float)
    if left.shape != right.shape:
        raise ValueError("analytic and numerical must have the same shape")
    if left.size == 0:
        raise ValueError("inputs must not be empty")
    return float(np.max(np.abs(left - right)))


def check_gradient(
    analytic: ArrayLike,
    numerical: ArrayLike,
    tolerance: float = 1e-4,
) -> bool:
    """误差不超过 tolerance 时返回 True。"""
    if tolerance < 0:
        raise ValueError("tolerance must be non-negative")
    return max_abs_error(analytic, numerical) <= tolerance
