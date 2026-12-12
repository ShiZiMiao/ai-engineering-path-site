"""一维/二维全量梯度下降：历史、停止条件与发散检测。"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike

ScalarGradient = Callable[[float], float]
ScalarLoss = Callable[[float], float]
VectorGradient = Callable[[np.ndarray], np.ndarray]
VectorLoss = Callable[[np.ndarray], float]

LOSS_LIMIT = 1e12


@dataclass(frozen=True)
class DescentTrace:
    """一次梯度下降的轨迹；params 每项是一组参数。"""

    params: list[tuple[float, ...]]
    losses: list[float]
    converged: bool
    stop_reason: str


def _check_lr(lr: float) -> None:
    if not np.isfinite(lr) or lr <= 0:
        raise ValueError("lr must be a positive finite number")


def _check_max_iter(max_iter: int) -> None:
    if max_iter < 0:
        raise ValueError("max_iter must be non-negative")


def _check_tol(tol: float) -> None:
    if not np.isfinite(tol) or tol < 0:
        raise ValueError("tol must be a non-negative finite number")


def gradient_descent_1d(
    grad: ScalarGradient,
    start: float,
    lr: float,
    loss: ScalarLoss,
    max_iter: int = 100,
    tol: float = 1e-8,
) -> DescentTrace:
    """k <- k - lr * grad(k)，返回参数/损失历史与停止原因。"""
    _check_lr(lr)
    _check_max_iter(max_iter)
    _check_tol(tol)
    k = float(start)
    first_loss = float(loss(k))
    if not np.isfinite(first_loss):
        raise ValueError("initial loss must be finite")
    params: list[tuple[float, ...]] = [(k,)]
    losses: list[float] = [first_loss]

    for _ in range(max_iter):
        g = float(grad(k))
        if not np.isfinite(g):
            return DescentTrace(params, losses, False, "diverged")
        if abs(g) <= tol:
            return DescentTrace(params, losses, True, "gradient")
        next_k = k - lr * g
        if not np.isfinite(next_k):
            return DescentTrace(params, losses, False, "diverged")
        next_loss = float(loss(next_k))
        if not np.isfinite(next_loss) or abs(next_loss) > LOSS_LIMIT:
            return DescentTrace(params, losses, False, "diverged")
        params.append((next_k,))
        losses.append(next_loss)
        k = next_k

    return DescentTrace(params, losses, False, "max_iter")


def gradient_descent_2d(
    grad: VectorGradient,
    start: ArrayLike,
    lr: float,
    loss: VectorLoss,
    max_iter: int = 200,
    tol: float = 1e-8,
) -> DescentTrace:
    """二维版本：每个分量同时按负梯度更新；只做显式分量更新。"""
    _check_lr(lr)
    _check_max_iter(max_iter)
    _check_tol(tol)
    point = np.asarray(start, dtype=float)
    if point.shape != (2,):
        raise ValueError("start must have shape (2,)")
    if not np.all(np.isfinite(point)):
        raise ValueError("start must be finite")
    first_loss = float(loss(point))
    if not np.isfinite(first_loss):
        raise ValueError("initial loss must be finite")
    params: list[tuple[float, ...]] = [(float(point[0]), float(point[1]))]
    losses: list[float] = [first_loss]

    for _ in range(max_iter):
        g = np.asarray(grad(point), dtype=float)
        if g.shape != point.shape:
            raise ValueError("grad must return the same shape as start")
        if not np.all(np.isfinite(g)):
            return DescentTrace(params, losses, False, "diverged")
        if float(np.linalg.norm(g)) <= tol:
            return DescentTrace(params, losses, True, "gradient")
        next_a = point[0] - lr * g[0]
        next_b = point[1] - lr * g[1]
        next_point = np.array([next_a, next_b], dtype=float)
        if not np.all(np.isfinite(next_point)):
            return DescentTrace(params, losses, False, "diverged")
        next_loss = float(loss(next_point))
        if not np.isfinite(next_loss) or abs(next_loss) > LOSS_LIMIT:
            return DescentTrace(params, losses, False, "diverged")
        params.append((float(next_point[0]), float(next_point[1])))
        losses.append(next_loss)
        point = next_point

    return DescentTrace(params, losses, False, "max_iter")
