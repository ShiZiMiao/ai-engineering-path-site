"""最小二乘拟合与损失。"""

from __future__ import annotations

import numpy as np


def minmax_fit(x: np.ndarray) -> tuple[float, float]:
    """只用训练集拟合 min-max 的上下界。"""
    if x.size == 0:
        raise ValueError("x must not be empty")
    low = float(np.min(x))
    high = float(np.max(x))
    if high <= low:
        raise ValueError("x must have more than one distinct value")
    return low, high


def minmax_apply(x: np.ndarray, low: float, high: float) -> np.ndarray:
    """用给定上下界变换；验证/测试集只变换，不重新拟合。"""
    if high <= low:
        raise ValueError("high must be greater than low")
    return (x - low) / (high - low)


def design_matrix(x: np.ndarray, degree: int) -> np.ndarray:
    """构造 [1, x, x^2, ..., x^degree] 的特征矩阵。"""
    if degree < 0:
        raise ValueError("degree must be non-negative")
    if x.ndim != 1:
        raise ValueError("x must be one-dimensional")
    return np.column_stack([x**power for power in range(degree + 1)])


def fit_lstsq(features: np.ndarray, target: np.ndarray) -> np.ndarray:
    """用现成的最小二乘求解器拟合系数；不展开推导。"""
    if features.ndim != 2 or target.ndim != 1:
        raise ValueError("features must be 2D and target must be 1D")
    if features.shape[0] != target.shape[0]:
        raise ValueError("features and target must have the same rows")
    weights, *_ = np.linalg.lstsq(features, target, rcond=None)
    return weights


def predict(features: np.ndarray, weights: np.ndarray) -> np.ndarray:
    """线性预测：特征矩阵乘系数。"""
    if features.ndim != 2 or weights.ndim != 1:
        raise ValueError("features must be 2D and weights must be 1D")
    if features.shape[1] != weights.shape[0]:
        raise ValueError("feature columns must match weight length")
    return features @ weights


def mse(target: np.ndarray, prediction: np.ndarray) -> float:
    """均方误差；单位是目标单位的平方。"""
    if target.shape != prediction.shape:
        raise ValueError("target and prediction must have the same shape")
    if target.size == 0:
        raise ValueError("target must not be empty")
    return float(np.mean((target - prediction) ** 2))
