"""第 23 章：向量长度、点积、余弦相似度与相似度矩阵。"""

from __future__ import annotations

import numpy as np


def l2_norm(vector: np.ndarray) -> float:
    """L2 范数：各分量平方和再开方。"""
    return float(np.sqrt(np.sum(vector * vector)))


def l1_norm(vector: np.ndarray) -> float:
    """L1 范数：各分量绝对值之和。"""
    return float(np.sum(np.abs(vector)))


def dot(left: np.ndarray, right: np.ndarray) -> float:
    """点积：对应分量相乘再求和。"""
    if left.shape != right.shape:
        raise ValueError(f"shape mismatch: {left.shape} vs {right.shape}")
    return float(np.sum(left * right))


def cosine_similarity(left: np.ndarray, right: np.ndarray) -> float:
    """余弦相似度；零向量没有方向，直接报错而不是返回 NaN。"""
    left_norm = l2_norm(left)
    right_norm = l2_norm(right)
    if left_norm == 0.0 or right_norm == 0.0:
        raise ValueError("cosine is undefined for a zero vector")
    return dot(left, right) / (left_norm * right_norm)


def normalize_rows(matrix: np.ndarray) -> np.ndarray:
    """把每一行除以自己的 L2 范数；结果每行长度约为 1。"""
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    if np.any(norms == 0.0):
        raise ValueError("cannot normalize a zero row")
    return matrix / norms


def cosine_matrix(matrix: np.ndarray) -> np.ndarray:
    """一行矩阵乘法算完两两余弦：先按行归一化，再乘转置。"""
    unit = normalize_rows(matrix)
    return unit @ unit.T
