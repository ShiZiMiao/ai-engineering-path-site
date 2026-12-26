"""第 23 章练习起点：4 个 TODO；tests/test_practice.py 默认逐条 skip。"""

from __future__ import annotations

import numpy as np


def l2_norm(vector: np.ndarray) -> float:
    """TODO 1：返回 L2 范数。"""
    raise NotImplementedError("TODO 1: l2_norm")


def cosine_similarity(left: np.ndarray, right: np.ndarray) -> float:
    """TODO 2：返回余弦相似度；零向量抛 ValueError。"""
    raise NotImplementedError("TODO 2: cosine_similarity")


def normalize_rows(matrix: np.ndarray) -> np.ndarray:
    """TODO 3：按行归一化；零行抛 ValueError。"""
    raise NotImplementedError("TODO 3: normalize_rows")


def rank_k_reconstruction(
    u: np.ndarray,
    s: np.ndarray,
    vt: np.ndarray,
    k: int,
) -> np.ndarray:
    """TODO 4：用前 k 个奇异值重构矩阵。"""
    raise NotImplementedError("TODO 4: rank_k_reconstruction")
