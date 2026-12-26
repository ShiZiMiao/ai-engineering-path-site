"""b09 统计最小实现：正态分布、两比例检验、卡方/SRM、样本量/功效与逻辑回归。

教学最小实现，不是生产统计库；只服务本章的合成夹具与最小对照，
不引入 scipy/statsmodels 等外部库。读数只作本机复跑演示，不是平台实验结论。
"""

from __future__ import annotations

import math
from typing import Any, Sequence

import numpy as np


def normal_cdf(value: float) -> float:
    """标准正态分布函数 Φ(x)。"""
    return 0.5 * (1.0 + math.erf(float(value) / math.sqrt(2.0)))


def normal_quantile(probability: float) -> float:
    """标准正态分位数（二分法反解 Φ，精度 1e-12；概率须在 (0, 1) 内）。"""
    if not 0.0 < probability < 1.0:
        raise ValueError("probability must be in (0, 1)")
    low, high = -10.0, 10.0
    for _ in range(200):
        mid = (low + high) / 2.0
        if normal_cdf(mid) < probability:
            low = mid
        else:
            high = mid
    return (low + high) / 2.0


def z_for_alpha(alpha: float) -> float:
    """双侧检验的临界 z：z_{1−α/2}。"""
    if not 0.0 < alpha < 1.0:
        raise ValueError("alpha must be in (0, 1)")
    return normal_quantile(1.0 - alpha / 2.0)


def two_sided_p_value(z_value: float) -> float:
    """由 z 值算双侧 p 值。"""
    return float(math.erfc(abs(float(z_value)) / math.sqrt(2.0)))


def two_proportion_test(
    control_success: int,
    control_n: int,
    treatment_success: int,
    treatment_n: int,
    alpha: float = 0.05,
) -> dict[str, Any]:
    """两比例比较：绝对差、相对提升、Wald 差值区间、合并比例 z 检验与双侧 p 值。"""
    if control_n <= 0 or treatment_n <= 0:
        raise ValueError("每组样本量必须大于 0")
    p_c = control_success / control_n
    p_t = treatment_success / treatment_n
    diff = p_t - p_c
    se_diff = math.sqrt(p_c * (1.0 - p_c) / control_n + p_t * (1.0 - p_t) / treatment_n)
    z_crit = z_for_alpha(alpha)
    pooled = (control_success + treatment_success) / (control_n + treatment_n)
    se_null = math.sqrt(pooled * (1.0 - pooled) * (1.0 / control_n + 1.0 / treatment_n))
    z_value = diff / se_null if se_null > 0 else 0.0
    return {
        "control_success": int(control_success),
        "control_n": int(control_n),
        "treatment_success": int(treatment_success),
        "treatment_n": int(treatment_n),
        "control_rate": p_c,
        "treatment_rate": p_t,
        "diff": diff,
        "relative_lift": diff / p_c if p_c > 0 else None,
        "ci_low": diff - z_crit * se_diff,
        "ci_high": diff + z_crit * se_diff,
        "z": z_value,
        "p_value": two_sided_p_value(z_value),
    }


def chi_square_sf(statistic: float, degrees_of_freedom: int) -> float:
    """卡方分布上尾概率；本章 SRM 只用 df=1，按 erfc(sqrt(x/2)) 精确计算，其他自由度报错。"""
    if degrees_of_freedom != 1:
        raise ValueError("本章只实现 df=1 的卡方上尾概率（SRM 两桶检验）")
    stat = max(float(statistic), 0.0)
    return float(math.erfc(math.sqrt(stat / 2.0)))


def srm_p_value(counts: Sequence[int], expected_probs: Sequence[float]) -> float:
    """SRM（样本比例失配）卡方检验 p 值：观测计数 vs 期望比例，df = 桶数 − 1。"""
    observed = [int(value) for value in counts]
    probs = [float(value) for value in expected_probs]
    if len(observed) != len(probs):
        raise ValueError("counts 与 expected_probs 长度必须一致")
    if sum(observed) <= 0:
        raise ValueError("总计数必须大于 0")
    if any(value <= 0.0 for value in probs):
        raise ValueError("expected_probs 必须为正")
    total = sum(observed)
    prob_total = sum(probs)
    statistic = 0.0
    for count, prob in zip(observed, probs):
        expected = total * prob / prob_total
        statistic += (count - expected) ** 2 / expected
    return chi_square_sf(statistic, len(observed) - 1)


def logistic_fit(
    features: Sequence[Sequence[float]],
    labels: Sequence[int],
    l2: float = 0.05,
    learning_rate: float = 0.3,
    steps: int = 400,
    sample_weights: Sequence[float] | None = None,
) -> dict[str, Any]:
    """教学最小逻辑回归：批量梯度下降 + L2（不惩罚截距）；返回权重与迭代损失。"""
    x = np.asarray(features, dtype=float)
    y = np.asarray(labels, dtype=float)
    if x.ndim != 2 or x.shape[0] != y.shape[0]:
        raise ValueError("features 与 labels 行数必须一致")
    n, d = x.shape
    weights = np.asarray(sample_weights, dtype=float) if sample_weights is not None else np.ones(n)
    if weights.shape != (n,):
        raise ValueError("sample_weights 长度必须等于样本数")
    beta = np.zeros(d, dtype=float)
    losses: list[float] = []
    for _ in range(int(steps)):
        logits = x @ beta
        probs = 1.0 / (1.0 + np.exp(-np.clip(logits, -40.0, 40.0)))
        loss = float(np.mean(weights * (np.logaddexp(0.0, logits) - y * logits)))
        losses.append(loss)
        residual = weights * (probs - y)
        gradient = x.T @ residual / n
        gradient[1:] += l2 * beta[1:]
        beta -= learning_rate * gradient
    return {
        "weights": [float(value) for value in beta],
        "final_loss": losses[-1] if losses else None,
        "steps": int(steps),
    }


def logistic_predict(features: Sequence[Sequence[float]], weights: Sequence[float]) -> list[float]:
    """用逻辑回归权重预测概率。"""
    x = np.asarray(features, dtype=float)
    beta = np.asarray(weights, dtype=float)
    logits = x @ beta
    return [float(value) for value in 1.0 / (1.0 + np.exp(-np.clip(logits, -40.0, 40.0)))]


def required_sample_size_per_arm(
    base_rate: float,
    mde_abs: float,
    alpha: float = 0.05,
    power: float = 0.8,
) -> int:
    """两比例样本量估算：给定基线率、绝对 MDE、α 与功效，返回每组所需样本量（向上取整）。"""
    if not 0.0 < base_rate < 1.0:
        raise ValueError("base_rate must be in (0, 1)")
    if mde_abs <= 0.0:
        raise ValueError("mde_abs must be > 0")
    if not 0.0 < alpha < 1.0 or not 0.0 < power < 1.0:
        raise ValueError("alpha and power must be in (0, 1)")
    p1 = base_rate
    p2 = base_rate + mde_abs
    if p2 >= 1.0:
        raise ValueError("base_rate + mde_abs must be < 1")
    p_bar = (p1 + p2) / 2.0
    z_alpha = z_for_alpha(alpha)
    z_power = normal_quantile(power)
    numerator = (
        z_alpha * math.sqrt(2.0 * p_bar * (1.0 - p_bar)) + z_power * math.sqrt(p1 * (1.0 - p1) + p2 * (1.0 - p2))
    ) ** 2
    return int(math.ceil(numerator / (mde_abs**2)))


def two_proportion_power(
    control_rate: float,
    treatment_rate: float,
    n_per_arm: int,
    alpha: float = 0.05,
) -> float:
    """两比例检验的近似功效（正态近似）：给定两比例、每组样本量与 α，返回 1−β。"""
    if n_per_arm <= 0:
        raise ValueError("n_per_arm must be > 0")
    if not 0.0 <= control_rate <= 1.0 or not 0.0 <= treatment_rate <= 1.0:
        raise ValueError("rates must be in [0, 1]")
    diff = abs(treatment_rate - control_rate)
    p_bar = (control_rate + treatment_rate) / 2.0
    se_null = math.sqrt(2.0 * p_bar * (1.0 - p_bar) / n_per_arm)
    se_alt = math.sqrt((control_rate * (1.0 - control_rate) + treatment_rate * (1.0 - treatment_rate)) / n_per_arm)
    if se_alt == 0.0:
        return 1.0 if diff > 0 else 0.0
    z_alpha = z_for_alpha(alpha)
    upper = normal_cdf((diff - z_alpha * se_null) / se_alt)
    lower = normal_cdf((-diff - z_alpha * se_null) / se_alt)
    return float(max(0.0, min(1.0, upper + lower)))


__all__ = [
    "chi_square_sf",
    "logistic_fit",
    "logistic_predict",
    "normal_cdf",
    "normal_quantile",
    "required_sample_size_per_arm",
    "srm_p_value",
    "two_proportion_power",
    "two_proportion_test",
    "two_sided_p_value",
    "z_for_alpha",
]
