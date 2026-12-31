"""第 25 章练习起点：10 个 TODO；tests/test_practice.py 默认逐条 skip。"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np
from numpy.typing import ArrayLike


def proportion_se(successes: int, n: int) -> float:
    """TODO 1：返回样本比例的标准误 sqrt(p_hat(1-p_hat)/n)。"""
    raise NotImplementedError("TODO 1: proportion_se")


def normal_ci(successes: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """TODO 2：返回比例的正态近似区间。"""
    raise NotImplementedError("TODO 2: normal_ci")


def wilson_ci(successes: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """TODO 3：返回 Wilson 区间。"""
    raise NotImplementedError("TODO 3: wilson_ci")


def two_proportion_ztest(
    successes_1: int,
    n_1: int,
    successes_2: int,
    n_2: int,
) -> dict[str, float]:
    """TODO 4：两比例 z 检验（合并 SE，无连续性校正），返回 diff/z/p_value。"""
    raise NotImplementedError("TODO 4: two_proportion_ztest")


def risk_difference_ci(
    successes_1: int,
    n_1: int,
    successes_2: int,
    n_2: int,
    z: float = 1.96,
) -> tuple[float, float]:
    """TODO 5：返回两比例差异的非合并 SE 区间。"""
    raise NotImplementedError("TODO 5: risk_difference_ci")


def relative_lift(p_treatment: float, p_control: float) -> float:
    """TODO 6：返回相对提升 (p_treatment-p_control)/p_control。"""
    raise NotImplementedError("TODO 6: relative_lift")


def coverage_simulation(
    p: float,
    n: int,
    trials: int = 1000,
    z: float = 1.96,
    seed: int = 42,
) -> float:
    """TODO 7：模拟 trials 次，返回正态区间覆盖真值 p 的比例。"""
    raise NotImplementedError("TODO 7: coverage_simulation")


def bootstrap_ci(
    values: ArrayLike,
    statistic: Callable[[np.ndarray], float] = np.mean,
    n_resamples: int = 2000,
    seed: int = 42,
) -> tuple[float, float]:
    """TODO 8（L3）：返回百分位 bootstrap 的 95% 区间。"""
    raise NotImplementedError("TODO 8: bootstrap_ci")


def simulate_ab(
    n_per_arm: int = 100,
    p_control: float = 0.10,
    p_treatment: float = 0.125,
    seed: int = 42,
) -> tuple[np.ndarray, np.ndarray]:
    """TODO 9：先随机分组，再生成 0/1 结局；返回 (control, treatment)。"""
    raise NotImplementedError("TODO 9: simulate_ab")


def summarize_ab(
    control: ArrayLike,
    treatment: ArrayLike,
) -> dict[str, float]:
    """TODO 10：返回 p_control、p_treatment、diff、ci_low、ci_high。"""
    raise NotImplementedError("TODO 10: summarize_ab")
