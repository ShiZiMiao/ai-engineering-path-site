"""第 26 章练习起点：8 个 TODO；tests/test_practice.py 默认逐条 skip。"""

from __future__ import annotations

from collections.abc import Callable, Sequence

import numpy as np
from numpy.typing import ArrayLike

from descent import DescentTrace


def numerical_derivative(f: Callable[[float], float], x: float, h: float = 1e-5) -> float:
    """TODO 1：用中心差分返回 f 在 x 处的导数。"""
    raise NotImplementedError("TODO 1: numerical_derivative")


def quadratic_grad_1d(k: float, center: float = 3.0) -> float:
    """TODO 2：返回 (k - center)^2 对 k 的导数。"""
    raise NotImplementedError("TODO 2: quadratic_grad_1d")


def mse_grad_1d(k: float, xs: ArrayLike, ys: ArrayLike) -> float:
    """TODO 3：返回 MSE(k) = mean((k*x - y)^2) 对 k 的导数。"""
    raise NotImplementedError("TODO 3: mse_grad_1d")


def gradient_descent_1d(
    grad: Callable[[float], float],
    start: float,
    lr: float,
    loss: Callable[[float], float],
    max_iter: int = 100,
    tol: float = 1e-8,
) -> DescentTrace:
    """TODO 4：实现一维全量梯度下降，返回轨迹。"""
    raise NotImplementedError("TODO 4: gradient_descent_1d")


def gradient_descent_2d(
    grad: Callable[[np.ndarray], np.ndarray],
    start: ArrayLike,
    lr: float,
    loss: Callable[[np.ndarray], float],
    max_iter: int = 200,
    tol: float = 1e-8,
) -> DescentTrace:
    """TODO 5：实现二维全量梯度下降；只写两个分量的显式更新。"""
    raise NotImplementedError("TODO 5: gradient_descent_2d")


def check_gradient(
    analytic: ArrayLike,
    numerical: ArrayLike,
    tolerance: float = 1e-4,
) -> bool:
    """TODO 6：比较解析梯度与数值梯度的最大绝对误差。"""
    raise NotImplementedError("TODO 6: check_gradient")


def learning_rate_sweep(
    start: float,
    learning_rates: Sequence[float],
    steps: int = 20,
) -> list[tuple[float, float, bool]]:
    """TODO 7：对每个学习率跑 quadratic_1d，返回 (lr, 最终损失, 是否收敛)。"""
    raise NotImplementedError("TODO 7: learning_rate_sweep")


def pricing_optimal_k() -> float:
    """TODO 8：返回让 260*k = 280 的 k。"""
    raise NotImplementedError("TODO 8: pricing_optimal_k")
