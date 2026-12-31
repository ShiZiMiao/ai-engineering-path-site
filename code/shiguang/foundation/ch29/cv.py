"""交叉验证切分：K 折、分层 K 折、时间序列切分。

本章手写，不依赖 scikit-learn；第 30 章再对照 sklearn 的接口。
"""

from __future__ import annotations

from collections.abc import Callable, Sequence

import numpy as np
import pandas as pd


def kfold_indices(n: int, k: int = 5, seed: int = 42) -> list[tuple[np.ndarray, np.ndarray]]:
    """随机打乱后做 K 折；返回 (train_idx, val_idx) 列表。"""
    if k < 2 or k > n:
        raise ValueError("要求 2 <= k <= n")
    rng = np.random.default_rng(seed)
    order = rng.permutation(n)
    folds = np.array_split(order, k)
    out: list[tuple[np.ndarray, np.ndarray]] = []
    for i in range(k):
        val_idx = np.sort(folds[i])
        train_idx = np.sort(np.concatenate([folds[j] for j in range(k) if j != i]))
        out.append((train_idx, val_idx))
    return out


def stratified_kfold_indices(
    y: object, k: int = 5, seed: int = 42
) -> list[tuple[np.ndarray, np.ndarray]]:
    """按正/负例分别轮转分配，保持每折正例比例接近。"""
    labels = np.asarray(y, dtype=int)
    if labels.ndim != 1:
        raise ValueError("y 必须是一维数组")
    if not np.isin(labels, [0, 1]).all():
        raise ValueError("y 只能包含 0/1")
    if k < 2 or k > len(labels):
        raise ValueError("要求 2 <= k <= n")

    rng = np.random.default_rng(seed)
    folds: list[list[int]] = [[] for _ in range(k)]
    for cls in (0, 1):
        indices = np.where(labels == cls)[0]
        rng.shuffle(indices)
        for pos, idx in enumerate(indices):
            folds[pos % k].append(int(idx))

    out: list[tuple[np.ndarray, np.ndarray]] = []
    for i in range(k):
        val_idx = np.sort(np.asarray(folds[i], dtype=int))
        train_idx = np.setdiff1d(np.arange(len(labels)), val_idx)
        out.append((train_idx, val_idx))
    if any(labels[val_idx].sum() == 0 for _, val_idx in out):
        raise ValueError("至少一折没有正例；减小 k 或增加正例")
    return out


def time_series_splits(
    dates: Sequence[object], n_splits: int = 5
) -> list[tuple[np.ndarray, np.ndarray]]:
    """扩展窗口：训练在前、验证在后，绝不随机打乱。"""
    parsed = pd.to_datetime(pd.Series(dates))
    if parsed.isna().any():
        raise ValueError("dates 含无法解析的值")
    order = np.argsort(parsed.to_numpy())
    n = len(order)
    if n_splits < 1 or n < n_splits + 1:
        raise ValueError("样本太少，无法切分")
    test_size = n // (n_splits + 1)
    if test_size < 1:
        raise ValueError("每个验证块至少需要 1 行")

    out: list[tuple[np.ndarray, np.ndarray]] = []
    for i in range(n_splits):
        train_end = test_size * (i + 1)
        val_end = train_end + test_size
        train_idx = np.sort(order[:train_end])
        val_idx = np.sort(order[train_end:val_end])
        out.append((train_idx, val_idx))
    return out


def cross_validate(
    y_true: object,
    predictions: object,
    metric_fn: Callable[[np.ndarray, np.ndarray], float],
    splits: Sequence[tuple[np.ndarray, np.ndarray]],
) -> dict[str, object]:
    """在每折验证集上算指标；返回 values/mean/std。"""
    y = np.asarray(y_true)
    p = np.asarray(predictions)
    if len(y) != len(p):
        raise ValueError("y_true 与 predictions 长度不一致")
    values = [float(metric_fn(y[val_idx], p[val_idx])) for _, val_idx in splits]
    return {
        "values": values,
        "mean": float(np.mean(values)),
        "std": float(np.std(values, ddof=0)),
    }
