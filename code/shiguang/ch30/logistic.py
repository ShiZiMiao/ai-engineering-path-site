"""从零实现逻辑回归：Sigmoid + 交叉熵 + 批量梯度下降。"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from features import add_constant, apply_scaler, fit_scaler


@dataclass
class LogisticModel:
    """标准化空间里的逻辑回归模型。"""

    weights: np.ndarray
    x_mean: np.ndarray
    x_std: np.ndarray
    losses: list[float]
    iterations: int


def sigmoid(z: np.ndarray) -> np.ndarray:
    """把任意实数压到 (0, 1)；裁剪 z 只为避免 exp 溢出。"""
    z = np.clip(np.asarray(z, dtype=float), -500.0, 500.0)
    return 1.0 / (1.0 + np.exp(-z))


def cross_entropy(y_true: np.ndarray, proba: np.ndarray) -> float:
    """二分类交叉熵/对数损失；p 裁剪到 [1e-12, 1-1e-12] 防 log(0)。"""
    p = np.clip(np.asarray(proba, dtype=float), 1e-12, 1.0 - 1e-12)
    y = np.asarray(y_true, dtype=float)
    return float(-np.mean(y * np.log(p) + (1.0 - y) * np.log(1.0 - p)))


def logistic_gradient(xb: np.ndarray, y: np.ndarray, weights: np.ndarray) -> np.ndarray:
    """交叉熵对权重的梯度；xb 已含常数列。"""
    p = sigmoid(xb @ weights)
    return xb.T @ (p - y) / len(y)


def train_logistic(
    x: np.ndarray,
    y: np.ndarray,
    lr: float = 0.1,
    n_iter: int = 5000,
    tol: float = 1e-9,
) -> LogisticModel:
    """在标准化特征上做批量梯度下降；y 为 0/1。"""
    x_mean, x_std = fit_scaler(x)
    xb = add_constant(apply_scaler(x, x_mean, x_std))
    y = np.asarray(y, dtype=float)

    weights = np.zeros(xb.shape[1], dtype=float)
    losses: list[float] = []
    iterations = 0
    for step in range(1, n_iter + 1):
        grad = logistic_gradient(xb, y, weights)
        weights = weights - lr * grad
        loss = cross_entropy(y, sigmoid(xb @ weights))
        losses.append(loss)
        iterations = step
        if not np.isfinite(loss):
            break
        if np.linalg.norm(grad) < tol:
            break

    return LogisticModel(
        weights=weights,
        x_mean=x_mean,
        x_std=x_std,
        losses=losses,
        iterations=iterations,
    )


def predict_proba(model: LogisticModel, x: np.ndarray) -> np.ndarray:
    """返回 P(y=1|x)；不做校准。"""
    xb = add_constant(apply_scaler(x, model.x_mean, model.x_std))
    return sigmoid(xb @ model.weights)


def predict(model: LogisticModel, x: np.ndarray, threshold: float = 0.5) -> np.ndarray:
    """按阈值把概率变成 0/1；阈值是业务选择，不是模型自带真理。"""
    return (predict_proba(model, x) >= threshold).astype(int)
