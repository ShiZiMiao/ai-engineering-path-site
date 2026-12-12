"""第 24 章练习起点：8 个 TODO；tests/test_practice.py 默认逐条 skip。"""

from __future__ import annotations

from numpy.typing import ArrayLike


def bernoulli_pmf(k: int, p: float) -> float:
    """TODO 1：返回 Bernoulli(p) 在 k∈{0,1} 的概率。"""
    raise NotImplementedError("TODO 1: bernoulli_pmf")


def binomial_pmf(k: int, n: int, p: float) -> float:
    """TODO 2：返回二项分布 P(X=k)。"""
    raise NotImplementedError("TODO 2: binomial_pmf")


def normal_pdf(x: float, mu: float, sigma: float) -> float:
    """TODO 3：返回正态密度 1/(σ√(2π))·exp(−(x−μ)²/(2σ²))。"""
    raise NotImplementedError("TODO 3: normal_pdf")


def expected_value(values: ArrayLike, weights: ArrayLike | None = None) -> float:
    """TODO 4：返回期望；给 weights 时按概率加权。"""
    raise NotImplementedError("TODO 4: expected_value")


def variance(values: ArrayLike, weights: ArrayLike | None = None, ddof: int = 0) -> float:
    """TODO 5：返回方差；无 weights 时支持 ddof。"""
    raise NotImplementedError("TODO 5: variance")


def std(values: ArrayLike, weights: ArrayLike | None = None, ddof: int = 0) -> float:
    """TODO 6：返回标准差。"""
    raise NotImplementedError("TODO 6: std")


def conditional_probability(count_both: int, count_given: int) -> float:
    """TODO 7：用计数算 P(A|B)=P(A∩B)/P(B)。"""
    raise NotImplementedError("TODO 7: conditional_probability")


def bayes(prior: float, sensitivity: float, false_positive: float) -> float:
    """TODO 8：返回二分类贝叶斯后验 P(风险|标记)。"""
    raise NotImplementedError("TODO 8: bayes")
