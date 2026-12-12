"""第 31 章练习骨架：6 个必做 TODO + 3 个 L3 TODO。

测试默认 skip；填完一个 TODO，去掉对应测试的 skip 并跑一次。
"""

from __future__ import annotations

import numpy as np


def gini(y: np.ndarray) -> float:
    """TODO 1：二分类 Gini = 1 − p1² − p0²。"""
    raise NotImplementedError("TODO 1: 实现 Gini")


def variance(y: np.ndarray) -> float:
    """TODO 2：回归叶的方差/MSE。"""
    raise NotImplementedError("TODO 2: 实现方差")


def best_threshold_gini(x: np.ndarray, y: np.ndarray) -> float:
    """TODO 3：枚举相邻中点，返回加权 Gini 最低的阈值。"""
    raise NotImplementedError("TODO 3: 实现 Gini 最佳分裂")


def best_threshold_variance(x: np.ndarray, y: np.ndarray) -> float:
    """TODO 4：枚举相邻中点，返回加权方差最低的阈值。"""
    raise NotImplementedError("TODO 4: 实现方差最佳分裂")


def mean_absolute_error(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """TODO 5：平均绝对误差；不要调用 sklearn。"""
    raise NotImplementedError("TODO 5: 实现 MAE")


def impurity_importance(model, n_features: int) -> np.ndarray:
    """TODO 6：取 feature_importances_ 并归一化到和为 1。"""
    raise NotImplementedError("TODO 6: 实现不纯度重要性归一化")


def grow_stump(x: np.ndarray, y: np.ndarray, criterion: str = "gini") -> dict:
    """L3 TODO 7：只长一层，返回 {feature, threshold, left, right}。"""
    raise NotImplementedError("L3 TODO 7: 实现单层 CART")


def residual_update(prediction: np.ndarray, y: np.ndarray, lr: float) -> np.ndarray:
    """L3 TODO 8：GBDT 的一步更新 prediction + lr × 残差。"""
    raise NotImplementedError("L3 TODO 8: 实现残差更新")


def shapley_two_features(
    predict_fn,
    x_row: np.ndarray,
    baseline: np.ndarray,
) -> tuple[float, float]:
    """L3 TODO 9：两特征 Shapley 枚举；返回 (phi_1, phi_2)。"""
    raise NotImplementedError("L3 TODO 9: 实现两特征 Shapley")
