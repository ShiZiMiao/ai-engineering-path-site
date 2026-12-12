"""第 27 章练习：填完一个 TODO，就去掉对应测试的 skip。"""

from __future__ import annotations

import numpy as np


def mse(target: np.ndarray, prediction: np.ndarray) -> float:
    """均方误差；target 与 prediction 形状相同。"""
    raise NotImplementedError("TODO 1: implement MSE")


def split_indices(
    n: int,
    train_frac: float = 0.6,
    val_frac: float = 0.2,
    seed: int = 42,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """返回互不重叠的训练/验证/测试索引；余数归训练集。"""
    raise NotImplementedError("TODO 2: implement the 60/20/20 split")


def design_matrix(x: np.ndarray, degree: int) -> np.ndarray:
    """构造 [1, x, ..., x**degree] 的特征矩阵。"""
    raise NotImplementedError("TODO 3: build the polynomial design matrix")


def fit_degree(x_train: np.ndarray, y_train: np.ndarray, degree: int) -> np.ndarray:
    """用最小二乘拟合一个 degree 次多项式，返回系数。"""
    raise NotImplementedError("TODO 4: fit one degree")


def train_val_losses(
    x_train: np.ndarray,
    y_train: np.ndarray,
    x_val: np.ndarray,
    y_val: np.ndarray,
    degree: int,
) -> tuple[float, float]:
    """返回 (训练损失, 验证损失)，都用 MSE。"""
    raise NotImplementedError("TODO 5: compute train/val losses")


def choose_degree(results: dict[int, tuple[float, float]]) -> int:
    """按验证损失选次数；不要看测试集。"""
    raise NotImplementedError("TODO 6: choose by validation loss")


def learning_curve(
    x_train: np.ndarray,
    y_train: np.ndarray,
    x_val: np.ndarray,
    y_val: np.ndarray,
    degree: int,
    sizes: list[int],
) -> list[tuple[int, float, float]]:
    """L3：训练集大小 vs (size, train_loss, val_loss)。"""
    raise NotImplementedError("TODO 7 (L3): learning curve")


def shuffled_label_losses(
    x_train: np.ndarray,
    y_train: np.ndarray,
    x_val: np.ndarray,
    y_val: np.ndarray,
    degree: int,
    seed: int = 0,
) -> tuple[float, float]:
    """L3：打乱训练标签后，返回 (训练损失, 验证损失)。"""
    raise NotImplementedError("TODO 8 (L3): shuffled-label experiment")
