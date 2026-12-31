"""第 30 章练习骨架：6 个必做 TODO + 3 个 L3 TODO。

测试默认 skip；填完一个 TODO，去掉对应测试的 skip 并跑一次。
"""

from __future__ import annotations

import numpy as np


def linear_gradient(
    x: object,
    y: object,
    w: float,
    b: float,
) -> tuple[float, float]:
    """TODO 1：返回 MSE 对 w、b 的梯度；x/y 是一维数组。"""
    raise NotImplementedError("TODO 1: 实现线性回归梯度")


def sigmoid(z: object) -> np.ndarray:
    """TODO 2：实现 Sigmoid；大 |z| 不溢出。"""
    raise NotImplementedError("TODO 2: 实现 Sigmoid")


def cross_entropy(y_true: object, proba: object) -> float:
    """TODO 3：实现二分类交叉熵；p 裁剪防 log(0)。"""
    raise NotImplementedError("TODO 3: 实现交叉熵")


def logistic_gradient(
    x: object,
    y: object,
    w: float,
    b: float,
) -> tuple[float, float]:
    """TODO 4：返回交叉熵对 w、b 的梯度。"""
    raise NotImplementedError("TODO 4: 实现逻辑回归梯度")


def standardize(
    x_train: object,
    x_other: object,
) -> tuple[np.ndarray, np.ndarray]:
    """TODO 5：只用 x_train 的均值/标准差，返回 (train_scaled, other_scaled)。"""
    raise NotImplementedError("TODO 5: 实现只在训练集拟合的标准化")


def classification_metrics(
    y_true: object,
    proba: object,
    threshold: float = 0.5,
) -> dict[str, float]:
    """TODO 6：返回 accuracy/precision/recall/f1；分母为 0 时返回 0。"""
    raise NotImplementedError("TODO 6: 实现分类指标")


def closed_form_weights(x: object, y: object) -> np.ndarray:
    """L3 TODO 7：用常数列 + lstsq 返回闭式解权重。"""
    raise NotImplementedError("L3 TODO 7: 实现正规方程/最小二乘")


def stable_cross_entropy(y_true: object, z: object) -> float:
    """L3 TODO 8：从 logits 直接算交叉熵，避免 p 下溢。"""
    raise NotImplementedError("L3 TODO 8: 实现稳定交叉熵")


def l2_gradient(weights: object, lam: float) -> np.ndarray:
    """L3 TODO 9：返回 L2 惩罚 (lam/2)||w||² 对 w 的梯度。"""
    raise NotImplementedError("L3 TODO 9: 实现 L2 梯度")
