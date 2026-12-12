"""第 25 章：比例/均值的标准误、置信区间、两比例检验与效应量。

主公式全部手写；scipy 只用于 t 分位数与交叉核对。所有函数都显式检查
输入，避免把 0 分母、非法概率或空样本悄悄算成一个数。
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np
from numpy.typing import ArrayLike
from scipy import stats


def _check_probability(value: float, name: str) -> None:
    if not 0.0 <= value <= 1.0:
        raise ValueError(f"{name} must be in [0, 1], got {value}")


def _check_counts(successes: int, n: int, name: str = "sample") -> None:
    if n <= 0:
        raise ValueError(f"{name} n must be > 0, got {n}")
    if not 0 <= successes <= n:
        raise ValueError(f"{name} successes must be in [0, {n}], got {successes}")


def _check_confidence(confidence: float) -> None:
    if not 0.0 < confidence < 1.0:
        raise ValueError(f"confidence must be in (0, 1), got {confidence}")


def proportion_se(successes: int, n: int) -> float:
    """样本比例的标准误：sqrt(p_hat(1-p_hat)/n)。"""
    _check_counts(successes, n)
    p_hat = successes / n
    return math.sqrt(p_hat * (1.0 - p_hat) / n)


def normal_critical(confidence: float = 0.95) -> float:
    """双侧正态临界值；95% 对应约 1.96。"""
    _check_confidence(confidence)
    return float(stats.norm.ppf(0.5 + confidence / 2.0))


def normal_ci(
    successes: int,
    n: int,
    confidence: float = 0.95,
) -> tuple[float, float]:
    """比例的正态近似区间；n 小或 p 接近 0/1 时只作对照。"""
    _check_confidence(confidence)
    _check_counts(successes, n)
    p_hat = successes / n
    margin = normal_critical(confidence) * math.sqrt(p_hat * (1.0 - p_hat) / n)
    return (max(0.0, p_hat - margin), min(1.0, p_hat + margin))


def wilson_ci(
    successes: int,
    n: int,
    confidence: float = 0.95,
) -> tuple[float, float]:
    """Wilson 区间；小样本/接近 0/1 时比正态近似稳。"""
    _check_confidence(confidence)
    _check_counts(successes, n)
    p_hat = successes / n
    z = normal_critical(confidence)
    denominator = 1.0 + z * z / n
    center = (p_hat + z * z / (2.0 * n)) / denominator
    half = (z / denominator) * math.sqrt(p_hat * (1.0 - p_hat) / n + z * z / (4.0 * n * n))
    return (max(0.0, center - half), min(1.0, center + half))


def two_proportion_ztest(
    successes_1: int,
    n_1: int,
    successes_2: int,
    n_2: int,
) -> dict[str, float]:
    """两比例 z 检验（合并 SE，无连续性校正）；diff = p1 - p2。"""
    _check_counts(successes_1, n_1, "group 1")
    _check_counts(successes_2, n_2, "group 2")
    p_1 = successes_1 / n_1
    p_2 = successes_2 / n_2
    diff = p_1 - p_2
    pooled = (successes_1 + successes_2) / (n_1 + n_2)
    if pooled in (0.0, 1.0):
        raise ValueError("pooled proportion is 0 or 1; z test is undefined")
    pooled_se = math.sqrt(pooled * (1.0 - pooled) * (1.0 / n_1 + 1.0 / n_2))
    z = diff / pooled_se
    p_value = math.erfc(abs(z) / math.sqrt(2.0))
    return {
        "p_1": p_1,
        "p_2": p_2,
        "diff": diff,
        "pooled": pooled,
        "pooled_se": pooled_se,
        "z": z,
        "p_value": p_value,
    }


def risk_difference_ci(
    successes_1: int,
    n_1: int,
    successes_2: int,
    n_2: int,
    confidence: float = 0.95,
) -> dict[str, float]:
    """两比例差异的区间（非合并 SE）；diff = p1 - p2。"""
    _check_confidence(confidence)
    _check_counts(successes_1, n_1, "group 1")
    _check_counts(successes_2, n_2, "group 2")
    p_1 = successes_1 / n_1
    p_2 = successes_2 / n_2
    diff = p_1 - p_2
    se = math.sqrt(p_1 * (1.0 - p_1) / n_1 + p_2 * (1.0 - p_2) / n_2)
    margin = normal_critical(confidence) * se
    return {
        "diff": diff,
        "se": se,
        "low": diff - margin,
        "high": diff + margin,
    }


def relative_lift(p_treatment: float, p_control: float) -> float:
    """相对提升：(p_treatment - p_control) / p_control；分母必须 > 0。"""
    _check_probability(p_treatment, "p_treatment")
    _check_probability(p_control, "p_control")
    if p_control == 0.0:
        raise ValueError("p_control must be > 0 for relative lift")
    return (p_treatment - p_control) / p_control


def odds_ratio(
    a: int,
    b: int,
    c: int,
    d: int,
    correction: float = 0.0,
) -> float:
    """2×2 优势比 (a*d)/(b*c)；有零格时可加 0.5 校正。"""
    for value in (a, b, c, d):
        if value < 0:
            raise ValueError("cell counts must be non-negative")
    if correction < 0.0:
        raise ValueError("correction must be >= 0")
    if any(value == 0 for value in (a, b, c, d)):
        if correction == 0.0:
            raise ValueError("zero cell; pass correction=0.5 or avoid odds ratio")
        a, b, c, d = (value + correction for value in (a, b, c, d))
    denominator = b * c
    if denominator == 0:
        return math.inf if a * d > 0 else math.nan
    return (a * d) / denominator


def mean_ci_t(
    values: ArrayLike,
    confidence: float = 0.95,
) -> dict[str, float]:
    """均值的 t 区间；只用于连续量，不用于比例。"""
    _check_confidence(confidence)
    data = np.asarray(values, dtype=np.float64)
    if data.ndim != 1:
        raise ValueError("values must be one-dimensional")
    if data.size < 2:
        raise ValueError("at least two values are required")
    if not np.all(np.isfinite(data)):
        raise ValueError("values must be finite")
    n = int(data.size)
    mean = float(data.mean())
    sd = float(data.std(ddof=1))
    se = sd / math.sqrt(n)
    df = n - 1
    critical = float(stats.t.ppf(0.5 + confidence / 2.0, df))
    margin = critical * se
    return {
        "n": float(n),
        "mean": mean,
        "sd": sd,
        "se": se,
        "df": float(df),
        "critical": critical,
        "low": mean - margin,
        "high": mean + margin,
    }


def coverage_simulation(
    p: float,
    n: int,
    trials: int = 1000,
    confidence: float = 0.95,
    rng: np.random.Generator | None = None,
    seed: int = 42,
) -> dict[str, Any]:
    """在已知 p 下重复抽样，数 95% 正态区间覆盖真值的次数。"""
    _check_probability(p, "p")
    _check_confidence(confidence)
    if n <= 0:
        raise ValueError("n must be > 0")
    if trials <= 0:
        raise ValueError("trials must be > 0")
    generator = rng if rng is not None else np.random.default_rng(seed)
    counts = generator.binomial(n, p, size=trials)
    p_hat = counts / n
    se = np.sqrt(p_hat * (1.0 - p_hat) / n)
    z = normal_critical(confidence)
    low = p_hat - z * se
    high = p_hat + z * se
    cover = (low <= p) & (p <= high)
    return {
        "p": p,
        "n": n,
        "trials": trials,
        "confidence": confidence,
        "cover_count": int(cover.sum()),
        "coverage": float(cover.mean()),
        "low": low,
        "high": high,
    }


def exact_coverage(
    p: float,
    n: int,
    confidence: float = 0.95,
    method: str = "normal",
) -> float:
    """逐项计算区间覆盖率：对 k=0..n 用二项概率加权。

    这是“名义置信水平”与“实际覆盖率”的桥：区间公式不变，但
    在给定 n/p 下，覆盖真值的概率可以精确加出来。
    """
    _check_probability(p, "p")
    _check_confidence(confidence)
    if n <= 0:
        raise ValueError("n must be > 0")
    if method not in {"normal", "wilson"}:
        raise ValueError("method must be 'normal' or 'wilson'")
    total = 0.0
    for k in range(n + 1):
        if method == "normal":
            low, high = normal_ci(k, n, confidence)
        else:
            low, high = wilson_ci(k, n, confidence)
        probability = math.comb(n, k) * (p**k) * ((1.0 - p) ** (n - k))
        if low <= p <= high:
            total += probability
    return total


def chi_square_crosscheck(table: list[list[int]]) -> dict[str, float]:
    """2×2 卡方交叉核对；只作工具层对照，不改变正文结论。"""
    observed = np.asarray(table, dtype=np.float64)
    if observed.shape != (2, 2):
        raise ValueError("table must be 2×2")
    chi2, p_value, dof, expected = stats.chi2_contingency(observed, correction=False)
    return {
        "chi2": float(chi2),
        "p_value": float(p_value),
        "dof": float(dof),
        "min_expected": float(expected.min()),
    }


def fisher_crosscheck(table: list[list[int]]) -> float:
    """2×2 Fisher 精确检验的 p 值；同样只作交叉核对。"""
    observed = np.asarray(table, dtype=np.int64)
    if observed.shape != (2, 2):
        raise ValueError("table must be 2×2")
    _, p_value = stats.fisher_exact(observed.tolist(), alternative="two-sided")
    return float(p_value)


def binomtest_crosscheck(successes: int, n: int, p: float = 0.5) -> dict[str, float]:
    """单比例精确二项检验交叉核对；不用于两比例比较。"""
    _check_probability(p, "p")
    _check_counts(successes, n)
    result = stats.binomtest(successes, n, p=p, alternative="two-sided")
    ci = result.proportion_ci(confidence_level=0.95, method="exact")
    return {
        "p_value": float(result.pvalue),
        "ci_low": float(ci.low),
        "ci_high": float(ci.high),
    }


def ttest_1samp_crosscheck(values: ArrayLike, popmean: float) -> dict[str, float]:
    """单均值 t 检验交叉核对；只用于均值。"""
    data = np.asarray(values, dtype=np.float64)
    if data.ndim != 1 or data.size < 2:
        raise ValueError("values must be one-dimensional with n >= 2")
    result = stats.ttest_1samp(data, popmean, alternative="two-sided")
    return {"statistic": float(result.statistic), "p_value": float(result.pvalue)}
