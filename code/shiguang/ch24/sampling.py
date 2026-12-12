"""第 24 章：二项模拟、running proportion 与 seed。"""

from __future__ import annotations

import numpy as np


def simulate_completion_counts(
    n_orders: int = 44,
    p: float = 32.0 / 44.0,
    trials: int = 1000,
    rng: np.random.Generator | None = None,
) -> np.ndarray:
    """模拟 trials 批、每批 n_orders 个订单的完成数。"""
    if n_orders < 1:
        raise ValueError("n_orders must be >= 1")
    if trials < 1:
        raise ValueError("trials must be >= 1")
    if not 0.0 <= p <= 1.0:
        raise ValueError("p must be in [0, 1]")
    generator = rng if rng is not None else np.random.default_rng(42)
    return generator.binomial(n_orders, p, size=trials)


def running_proportion(
    p: float,
    n: int,
    rng: np.random.Generator | None = None,
) -> np.ndarray:
    """一次长模拟：前 k 个订单的完成比例，用于看大数定律直觉。"""
    if n < 1:
        raise ValueError("n must be >= 1")
    if not 0.0 <= p <= 1.0:
        raise ValueError("p must be in [0, 1]")
    generator = rng if rng is not None else np.random.default_rng(42)
    draws = generator.random(n) < p
    return np.cumsum(draws) / np.arange(1, n + 1)


def simulate_summary(counts: np.ndarray) -> dict[str, float]:
    """给正文/CLI 用的模拟摘要；不把它当置信区间。"""
    if counts.size == 0:
        raise ValueError("counts must not be empty")
    return {
        "trials": float(counts.size),
        "mean": float(counts.mean()),
        "std": float(counts.std(ddof=1)),
        "min": float(counts.min()),
        "max": float(counts.max()),
    }
