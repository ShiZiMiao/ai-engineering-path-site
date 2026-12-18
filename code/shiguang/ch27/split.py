"""训练/验证/测试索引划分。"""

from __future__ import annotations

import numpy as np


def split_indices(
    n: int,
    train_frac: float = 0.6,
    val_frac: float = 0.2,
    seed: int = 42,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """按比例返回三个互不重叠的索引数组；余数归训练集。"""
    if n <= 0:
        raise ValueError("n must be positive")
    if not 0 < train_frac < 1 or not 0 < val_frac < 1:
        raise ValueError("fractions must be in (0, 1)")
    if train_frac + val_frac >= 1:
        raise ValueError("train_frac + val_frac must be < 1")
    n_val = int(n * val_frac)
    n_test = int(n * (1.0 - train_frac - val_frac))
    n_train = n - n_val - n_test
    if min(n_train, n_val, n_test) <= 0:
        raise ValueError("n is too small for the requested split")
    order = np.random.default_rng(seed).permutation(n)
    train = order[:n_train]
    val = order[n_train : n_train + n_val]
    test = order[n_train + n_val :]
    union = np.concatenate([train, val, test])
    if not np.array_equal(np.sort(union), np.arange(n)):
        raise RuntimeError("split is not a partition")
    return train, val, test
