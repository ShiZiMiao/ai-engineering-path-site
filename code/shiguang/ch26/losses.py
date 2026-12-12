"""第 26 章损失函数：一维二次、MSE、二维二次；解析梯度。"""

from __future__ import annotations

from typing import overload

import numpy as np
from numpy.typing import ArrayLike


@overload
def quadratic_1d(k: float, center: float = 3.0) -> float: ...


@overload
def quadratic_1d(k: np.ndarray, center: float = 3.0) -> np.ndarray: ...


def quadratic_1d(k: float | np.ndarray, center: float = 3.0) -> float | np.ndarray:
    """一维二次损失 (k - center)^2；标量和数组都支持。"""
    return (k - center) ** 2


def quadratic_grad_1d(k: float, center: float = 3.0) -> float:
    """quadratic_1d 对 k 的导数：2(k - center)。"""
    return 2.0 * (k - center)


def _as_xy(xs: ArrayLike, ys: ArrayLike) -> tuple[np.ndarray, np.ndarray]:
    x = np.asarray(xs, dtype=float)
    y = np.asarray(ys, dtype=float)
    if x.ndim != 1 or y.ndim != 1:
        raise ValueError("xs and ys must be 1-D")
    if x.shape != y.shape:
        raise ValueError("xs and ys must have the same shape")
    if x.size == 0:
        raise ValueError("xs and ys must not be empty")
    if not np.all(np.isfinite(x)) or not np.all(np.isfinite(y)):
        raise ValueError("xs and ys must be finite")
    return x, y


def mse_1d(k: float, xs: ArrayLike, ys: ArrayLike) -> float:
    """预测 y_hat = k * x 的均方误差。"""
    x, y = _as_xy(xs, ys)
    return float(np.mean((k * x - y) ** 2))


def mse_grad_1d(k: float, xs: ArrayLike, ys: ArrayLike) -> float:
    """mse_1d 对 k 的导数：mean(2 (k x - y) x)。"""
    x, y = _as_xy(xs, ys)
    return float(np.mean(2.0 * (k * x - y) * x))


def quadratic_2d(
    params: ArrayLike,
    center: tuple[float, float] = (1.0, 2.0),
    curvature: tuple[float, float] = (1.0, 5.0),
) -> float:
    """二维二次损失 c_a (a - a0)^2 + c_b (b - b0)^2。"""
    p = np.asarray(params, dtype=float)
    if p.shape != (2,):
        raise ValueError("params must have shape (2,)")
    if curvature[0] <= 0 or curvature[1] <= 0:
        raise ValueError("curvature must be positive")
    return float(curvature[0] * (p[0] - center[0]) ** 2 + curvature[1] * (p[1] - center[1]) ** 2)


def quadratic_grad_2d(
    params: ArrayLike,
    center: tuple[float, float] = (1.0, 2.0),
    curvature: tuple[float, float] = (1.0, 5.0),
) -> np.ndarray:
    """quadratic_2d 的梯度 [2 c_a (a - a0), 2 c_b (b - b0)]。"""
    p = np.asarray(params, dtype=float)
    if p.shape != (2,):
        raise ValueError("params must have shape (2,)")
    if curvature[0] <= 0 or curvature[1] <= 0:
        raise ValueError("curvature must be positive")
    return np.array(
        [
            2.0 * curvature[0] * (p[0] - center[0]),
            2.0 * curvature[1] * (p[1] - center[1]),
        ],
        dtype=float,
    )
