"""b10 练习起点：照 TODO 补函数；tests/test_practice.py 默认逐条 skip。"""

from __future__ import annotations

from typing import Any, Sequence


def validate_definition(definition: dict[str, Any]) -> list[str]:
    """TODO 1：口径字段校验，问题列表；与 catalog.validate_definition 同口径。"""
    raise NotImplementedError("TODO 1: validate_definition")


def comparable_status(previous_version: str | None, version: str, quality_flag: str | None) -> str:
    """TODO 2：看板可比性标记：有质量标记 -> data_gap；版本变了 -> not_comparable；否则 ok。"""
    raise NotImplementedError("TODO 2: comparable_status")


def decompose_ratio_change(
    baseline_orders: float,
    baseline_eligible: float,
    compare_orders: float,
    compare_eligible: float,
) -> dict[str, float]:
    """TODO 3：比率指标变化拆为分子贡献与分母贡献，两者相加等于 delta。"""
    raise NotImplementedError("TODO 3: decompose_ratio_change")


def cumulative_lift(treated_rates: Sequence[float], holdout_rates: Sequence[float]) -> float:
    """TODO 4：逐周差值之和（队列累计增量）；两序列长度不同时报 ValueError。"""
    raise NotImplementedError("TODO 4: cumulative_lift")


def governance_issues(experiments: Sequence[dict[str, Any]]) -> dict[str, list[str]]:
    """TODO 5：按简化规则查缺报告（终态且无 report_id）与非法生命周期流转（见 governance.ALLOWED_TRANSITIONS）。"""
    raise NotImplementedError("TODO 5: governance_issues")


__all__ = [
    "comparable_status",
    "cumulative_lift",
    "decompose_ratio_change",
    "governance_issues",
    "validate_definition",
]
