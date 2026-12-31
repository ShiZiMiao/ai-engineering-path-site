"""C0 §2 特征值、SVD、条件数与低秩近似。"""

from __future__ import annotations

import math

import numpy as np


def eig_2x2_symmetric(a: float, b: float, c: float) -> np.ndarray:
    """对称矩阵 [[a, b], [b, c]] 的特征值，升序。"""
    trace = a + c
    det = a * c - b * b
    disc = max(trace * trace - 4.0 * det, 0.0)
    root = math.sqrt(disc)
    return np.array([(trace - root) / 2.0, (trace + root) / 2.0])


def condition_number(matrix: np.ndarray) -> float:
    sigma = np.linalg.svd(np.asarray(matrix, dtype=float), compute_uv=False)
    return float(sigma[0] / sigma[-1])


def singular_summary(matrix: np.ndarray) -> dict[str, object]:
    sigma = np.linalg.svd(np.asarray(matrix, dtype=float), compute_uv=False)
    return {
        "singular_values": sigma,
        "cond": float(sigma[0] / sigma[-1]),
        "rank": int(np.sum(sigma > 1e-12)),
    }


def low_rank_error(matrix: np.ndarray, rank: int) -> dict[str, float]:
    """最佳 rank 低秩近似的 Frobenius 绝对/相对误差。"""
    m = np.asarray(matrix, dtype=float)
    u, s, vt = np.linalg.svd(m, full_matrices=False)
    approx = (u[:, :rank] * s[:rank]) @ vt[:rank, :]
    diff = np.linalg.norm(m - approx)
    return {
        "frobenius_abs": float(diff),
        "frobenius_rel": float(diff / np.linalg.norm(m)),
    }


def lora_ratio(d: int, k: int, r: int) -> float:
    """ΔW = B A 的可训练参数比例：r(d+k) / (d k)。"""
    return r * (d + k) / (d * k)


def gd_quadratic_rate(kappa: float) -> float:
    """二次函数最坏情形收敛因子 (κ-1)/(κ+1)。"""
    return (kappa - 1.0) / (kappa + 1.0)


def steps_to_reduce(kappa: float, factor: float = 0.1) -> int:
    """最坏情形下把误差降到 factor 倍所需步数。"""
    rate = gd_quadratic_rate(kappa)
    return math.ceil(math.log(factor) / math.log(rate))
