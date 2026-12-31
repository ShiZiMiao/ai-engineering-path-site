"""C12 统计小工具：最近秩分位数与算术平均（只用标准库）。

口径：
- nearest_rank：升序后取第 ceil(p/100 × n) 个（1-based），p ∈ (0, 100]；
- 空列表抛 ValueError，不静默返回 0。
"""

from __future__ import annotations

import math


def nearest_rank(values: list[float], p: float) -> float:
    """最近秩分位数；values 非空，p ∈ (0, 100]。"""
    if not values:
        raise ValueError("nearest_rank requires non-empty values")
    if isinstance(p, bool) or not isinstance(p, (int, float)):
        raise ValueError("p must be a number in (0, 100]")
    if p <= 0 or p > 100:
        raise ValueError("p must be in (0, 100]")
    ordered = sorted(float(v) for v in values)
    rank = math.ceil(p / 100.0 * len(ordered))
    rank = max(1, min(len(ordered), rank))
    return ordered[rank - 1]


def mean(values: list[float]) -> float:
    """算术平均；空列表抛 ValueError。"""
    if not values:
        raise ValueError("mean requires non-empty values")
    return sum(float(v) for v in values) / len(values)
