"""b09 练习起点：照 TODO 补函数；tests/test_practice.py 默认逐条 skip。"""

from __future__ import annotations


def required_sample_size_per_arm(base_rate: float, mde_abs: float, alpha: float = 0.05, power: float = 0.8) -> int:
    """TODO 1：见 stats.required_sample_size_per_arm 同口径；基线率/MDE/α/功效 → 每组样本量。"""
    raise NotImplementedError("TODO 1: required_sample_size_per_arm")


def srm_p_value(control_count: int, treatment_count: int, expected_ratio: float = 0.5) -> float:
    """TODO 2：SRM 卡方 p 值（df=1），观测计数 vs 设计比例；与 stats.srm_p_value 同口径。"""
    raise NotImplementedError("TODO 2: srm_p_value")


def did_estimate(treated_pre: float, treated_post: float, control_pre: float, control_post: float) -> float:
    """TODO 3：DID = (treated_post − treated_pre) − (control_post − control_pre)。"""
    raise NotImplementedError("TODO 3: did_estimate")


def guardrail_degraded(control_rate: float, treatment_rate: float, margin: float = 0.005) -> bool:
    """TODO 4：处理组护栏率高于对照组且差值超过 margin 时返回 True。"""
    raise NotImplementedError("TODO 4: guardrail_degraded")


def top_bin_observed_uplift(
    control_success: int,
    control_n: int,
    treatment_success: int,
    treatment_n: int,
) -> float:
    """TODO 5：观测增量 = 处理组转化率 − 对照组转化率（分母为 0 返回 0.0）。"""
    raise NotImplementedError("TODO 5: top_bin_observed_uplift")


__all__ = [
    "did_estimate",
    "guardrail_degraded",
    "required_sample_size_per_arm",
    "srm_p_value",
    "top_bin_observed_uplift",
]
