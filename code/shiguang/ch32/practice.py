"""第 32 章练习骨架：6 个必做 TODO + 3 个 L3 TODO。

对应关系：TODO 1–3 = assign/update/inertia（必做 4）；TODO 4–5 =
zscore/pca_scores（必做 5）；TODO 6 = distance_to_centers（必做 7 的异常分数）。
测试默认 skip；填完一个 TODO，去掉对应测试的 skip 并跑一次。
"""

from __future__ import annotations

import numpy as np


def assign_labels(x: np.ndarray, centers: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """TODO 1：每个点到最近中心的标签与欧氏距离。"""
    raise NotImplementedError("TODO 1: 实现 assign_labels")


def update_centers(x: np.ndarray, labels: np.ndarray, k: int) -> np.ndarray:
    """TODO 2：按簇取均值，返回 (k, n_features)。"""
    raise NotImplementedError("TODO 2: 实现 update_centers")


def inertia(x: np.ndarray, centers: np.ndarray, labels: np.ndarray) -> float:
    """TODO 3：簇内平方和。"""
    raise NotImplementedError("TODO 3: 实现 inertia")


def zscore(x: np.ndarray) -> np.ndarray:
    """TODO 4：按列 z-score；ddof=0；零方差列保持 0。"""
    raise NotImplementedError("TODO 4: 实现 zscore")


def pca_scores(
    x_scaled: np.ndarray,
    n_components: int = 2,
) -> tuple[np.ndarray, np.ndarray]:
    """TODO 5：对 z-score 矩阵做 SVD，返回 (得分, 解释方差比)。"""
    raise NotImplementedError("TODO 5: 实现 pca_scores")


def distance_to_centers(x: np.ndarray, centers: np.ndarray) -> np.ndarray:
    """TODO 6：每个点到最近中心的欧氏距离。"""
    raise NotImplementedError("TODO 6: 实现 distance_to_centers")


def silhouette_simple(x: np.ndarray, labels: np.ndarray) -> float:
    """L3 TODO 7：手写轮廓系数；O(n²)，只用于小样本。"""
    raise NotImplementedError("L3 TODO 7: 实现 silhouette_simple")


def reconstruction_error(x_scaled: np.ndarray, n_components: int = 2) -> np.ndarray:
    """L3 TODO 8：PCA 前 q 个方向的平方重构误差。"""
    raise NotImplementedError("L3 TODO 8: 实现 reconstruction_error")


def kmeanspp_init(x: np.ndarray, k: int, seed: int = 2032) -> np.ndarray:
    """L3 TODO 9：k-means++ 初始化。"""
    raise NotImplementedError("L3 TODO 9: 实现 kmeanspp_init")
