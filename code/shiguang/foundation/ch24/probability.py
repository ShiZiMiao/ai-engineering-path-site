"""第 24 章：Bernoulli/二项 PMF、期望/方差、条件概率与贝叶斯。"""

from __future__ import annotations

import math

import numpy as np
from numpy.typing import ArrayLike


def _check_probability(value: float, name: str) -> None:
    if not 0.0 <= value <= 1.0:
        raise ValueError(f"{name} must be in [0, 1], got {value}")


def bernoulli_pmf(k: int, p: float) -> float:
    """一次成功/失败：P(X=1)=p，P(X=0)=1-p。"""
    _check_probability(p, "p")
    if k not in (0, 1):
        raise ValueError(f"k must be 0 or 1, got {k}")
    return p if k == 1 else 1.0 - p


def binomial_pmf(k: int, n: int, p: float) -> float:
    """n 次独立重复中恰好成功 k 次的概率。"""
    _check_probability(p, "p")
    if n < 0:
        raise ValueError(f"n must be >= 0, got {n}")
    if not 0 <= k <= n:
        raise ValueError(f"k must be in [0, {n}], got {k}")
    return math.comb(n, k) * (p**k) * ((1.0 - p) ** (n - k))


def normal_pdf(x: float | np.ndarray, mu: float, sigma: float) -> float | np.ndarray:
    """正态分布密度；只用于读曲线，不要求积分。"""
    if sigma <= 0.0:
        raise ValueError("sigma must be > 0")
    values = np.asarray(x, dtype=np.float64)
    density = np.exp(-0.5 * ((values - mu) / sigma) ** 2) / (sigma * math.sqrt(2.0 * math.pi))
    if np.ndim(x) == 0:
        return float(density)
    return density


def expected_value(values: ArrayLike, weights: ArrayLike | None = None) -> float:
    """离散分布的期望；给 weights 时按概率加权。"""
    data = np.asarray(values, dtype=np.float64)
    if data.size == 0:
        raise ValueError("values must not be empty")
    if weights is None:
        return float(np.mean(data))
    probabilities = np.asarray(weights, dtype=np.float64)
    if probabilities.shape != data.shape:
        raise ValueError(f"weights shape {probabilities.shape} != values shape {data.shape}")
    if np.any(probabilities < 0.0):
        raise ValueError("weights must be non-negative")
    if not np.isclose(float(probabilities.sum()), 1.0):
        raise ValueError("weights must sum to 1")
    return float(np.sum(data * probabilities))


def variance(values: ArrayLike, weights: ArrayLike | None = None, ddof: int = 0) -> float:
    """方差；无 weights 时按样本/总体 ddof 计算，有 weights 时按概率加权。"""
    data = np.asarray(values, dtype=np.float64)
    if data.size == 0:
        raise ValueError("values must not be empty")
    if weights is None:
        return float(np.var(data, ddof=ddof))
    probabilities = np.asarray(weights, dtype=np.float64)
    if probabilities.shape != data.shape:
        raise ValueError(f"weights shape {probabilities.shape} != values shape {data.shape}")
    if np.any(probabilities < 0.0):
        raise ValueError("weights must be non-negative")
    if not np.isclose(float(probabilities.sum()), 1.0):
        raise ValueError("weights must sum to 1")
    mean = float(np.sum(data * probabilities))
    return float(np.sum(probabilities * (data - mean) ** 2))


def std(values: ArrayLike, weights: ArrayLike | None = None, ddof: int = 0) -> float:
    """标准差 = 方差的平方根；单位与原始数据一致。"""
    return float(math.sqrt(variance(values, weights=weights, ddof=ddof)))


def conditional_probability(count_both: int, count_given: int) -> float:
    """P(A|B)=P(A∩B)/P(B)，用计数形式；分母为 0 时报错。"""
    if count_given <= 0:
        raise ValueError("count_given must be > 0")
    if count_both < 0 or count_both > count_given:
        raise ValueError("count_both must be in [0, count_given]")
    return count_both / count_given


def bayes(prior: float, sensitivity: float, false_positive: float) -> float:
    """二分类贝叶斯：P(风险|标记) = 敏感度×先验 / P(标记)。"""
    _check_probability(prior, "prior")
    _check_probability(sensitivity, "sensitivity")
    _check_probability(false_positive, "false_positive")
    p_flag = sensitivity * prior + false_positive * (1.0 - prior)
    if p_flag == 0.0:
        raise ValueError("P(flag) is zero; posterior is undefined")
    return sensitivity * prior / p_flag
