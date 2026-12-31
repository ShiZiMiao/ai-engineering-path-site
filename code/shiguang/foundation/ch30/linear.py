"""从零实现线性回归：z-score + 常数列 + 批量梯度下降。"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from features import add_constant, apply_scaler, fit_scaler


@dataclass
class LinearModel:
    """训练空间里的线性模型；预测时用保存的缩放参数换回原始单位。"""

    weights: np.ndarray
    x_mean: np.ndarray
    x_std: np.ndarray
    y_mean: float
    y_std: float
    losses: list[float]
    iterations: int


def mse(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """均方误差；y 与 pred 同单位。"""
    return float(np.mean((y_true - y_pred) ** 2))


def mse_gradient(xb: np.ndarray, y: np.ndarray, weights: np.ndarray) -> np.ndarray:
    """MSE 对权重的梯度；xb 已含常数列。"""
    residual = xb @ weights - y
    return (2.0 / len(y)) * xb.T @ residual


def train_linear(
    x: np.ndarray,
    y: np.ndarray,
    lr: float = 0.1,
    n_iter: int = 3000,
    tol: float = 1e-9,
    standardize: bool = True,
) -> LinearModel:
    """在标准化特征/标签上做批量梯度下降；返回可预测的模型。

    `standardize=False` 只用于复现“未标准化 + 大学习率”的失败版本；
    主线训练保持默认 True。
    """
    if standardize:
        x_mean, x_std = fit_scaler(x)
    else:
        x_mean = np.zeros(x.shape[1], dtype=float)
        x_std = np.ones(x.shape[1], dtype=float)
    xb = add_constant(apply_scaler(x, x_mean, x_std))
    y_mean = float(np.mean(y))
    y_std = float(np.std(y))
    y_std = 1.0 if y_std == 0.0 else y_std
    yz = (y - y_mean) / y_std

    weights = np.zeros(xb.shape[1], dtype=float)
    losses: list[float] = []
    iterations = 0
    for step in range(1, n_iter + 1):
        grad = mse_gradient(xb, yz, weights)
        weights = weights - lr * grad
        loss = mse(yz, xb @ weights)
        losses.append(loss)
        iterations = step
        if not np.isfinite(loss):
            break
        if np.linalg.norm(grad) < tol:
            break

    return LinearModel(
        weights=weights,
        x_mean=x_mean,
        x_std=x_std,
        y_mean=y_mean,
        y_std=y_std,
        losses=losses,
        iterations=iterations,
    )


def predict_linear(model: LinearModel, x: np.ndarray) -> np.ndarray:
    """用训练好的标准化参数预测原始单位的成交价。"""
    xb = add_constant(apply_scaler(x, model.x_mean, model.x_std))
    return model.y_mean + model.y_std * (xb @ model.weights)


def closed_form(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """L3：原始特征 + 常数列的最小二乘闭式解；只用于对照，不进入主线验收。"""
    xb = add_constant(x)
    weights, *_ = np.linalg.lstsq(xb, y, rcond=None)
    return weights
