"""第 23 章：SVD、低秩近似、能量占比与二维投影。"""

from __future__ import annotations

import numpy as np


def svd_components(matrix: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """返回 U、s、Vt；full_matrices=False 只保留有意义的 r 个方向。"""
    return np.linalg.svd(matrix, full_matrices=False)


def rank_k_reconstruction(
    u: np.ndarray,
    s: np.ndarray,
    vt: np.ndarray,
    k: int,
) -> np.ndarray:
    """用前 k 个奇异值重构矩阵。"""
    if not 1 <= k <= len(s):
        raise ValueError(f"k must be in [1, {len(s)}]")
    return (u[:, :k] * s[:k]) @ vt[:k, :]


def relative_reconstruction_error(matrix: np.ndarray, approximation: np.ndarray) -> float:
    """Frobenius 范数下的相对误差 ||A - A_k|| / ||A||。"""
    numerator = np.linalg.norm(matrix - approximation, ord="fro")
    denominator = np.linalg.norm(matrix, ord="fro")
    if denominator == 0.0:
        raise ValueError("cannot compute relative error for a zero matrix")
    return float(numerator / denominator)


def energy_share(singular_values: np.ndarray) -> np.ndarray:
    """每个奇异值平方占总能量的比例。"""
    total = float(np.sum(singular_values * singular_values))
    if total == 0.0:
        raise ValueError("cannot compute energy for zero singular values")
    return (singular_values * singular_values) / total


def project_2d(matrix: np.ndarray, vt: np.ndarray) -> np.ndarray:
    """把每一行投影到前两个右奇异向量上，得到 (n, 2) 坐标。"""
    if vt.shape[0] < 2:
        raise ValueError("need at least two right singular vectors")
    return matrix @ vt[:2, :].T
