"""第 25 章 L3：bootstrap 区间与置换检验。

两者都从已有样本重采样，不假设正态；但都不能凭空创造信息。
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np
from numpy.typing import ArrayLike


def _check_confidence(confidence: float) -> None:
    if not 0.0 < confidence < 1.0:
        raise ValueError(f"confidence must be in (0, 1), got {confidence}")


def bootstrap_ci(
    values: ArrayLike,
    statistic: Callable[[np.ndarray], float] = np.mean,
    n_resamples: int = 10_000,
    confidence: float = 0.95,
    rng: np.random.Generator | None = None,
    seed: int = 42,
) -> dict[str, float]:
    """百分位 bootstrap 区间；每次有放回抽同样本量。"""
    _check_confidence(confidence)
    data = np.asarray(values, dtype=np.float64)
    if data.ndim != 1:
        raise ValueError("values must be one-dimensional")
    if data.size == 0:
        raise ValueError("values must not be empty")
    if n_resamples <= 0:
        raise ValueError("n_resamples must be > 0")
    generator = rng if rng is not None else np.random.default_rng(seed)
    n = int(data.size)
    draws = np.empty(n_resamples, dtype=np.float64)
    for i in range(n_resamples):
        sample = generator.choice(data, size=n, replace=True)
        draws[i] = statistic(sample)
    alpha = 1.0 - confidence
    low, high = np.quantile(draws, [alpha / 2.0, 1.0 - alpha / 2.0])
    return {
        "n": float(n),
        "observed": float(statistic(data)),
        "n_resamples": float(n_resamples),
        "low": float(low),
        "high": float(high),
    }


def permutation_test(
    group_1: ArrayLike,
    group_2: ArrayLike,
    n_resamples: int = 2_000,
    rng: np.random.Generator | None = None,
    seed: int = 42,
) -> dict[str, float]:
    """两样本均值差的置换检验；双侧 p 值，diff = mean(group_1)-mean(group_2)。"""
    first = np.asarray(group_1, dtype=np.float64)
    second = np.asarray(group_2, dtype=np.float64)
    if first.ndim != 1 or second.ndim != 1:
        raise ValueError("groups must be one-dimensional")
    if first.size == 0 or second.size == 0:
        raise ValueError("groups must not be empty")
    if n_resamples <= 0:
        raise ValueError("n_resamples must be > 0")
    generator = rng if rng is not None else np.random.default_rng(seed)
    observed = float(first.mean() - second.mean())
    pooled = np.concatenate([first, second])
    n_first = int(first.size)
    extreme = 0
    for _ in range(n_resamples):
        generator.shuffle(pooled)
        diff = float(pooled[:n_first].mean() - pooled[n_first:].mean())
        if abs(diff) >= abs(observed):
            extreme += 1
    return {
        "observed_diff": observed,
        "n_resamples": float(n_resamples),
        "extreme": float(extreme),
        "p_value": (extreme + 1.0) / (n_resamples + 1.0),
    }
