"""B1 练习起点：照 TODO 补函数；tests/test_practice.py 默认逐条 skip。"""

from __future__ import annotations

from typing import Any


def window_zero_reason(row: dict[str, Any]) -> str:
    """TODO 1：返回一句话解释 days_since_last_active>90 且 90 天活动为 0 的窗口口径。"""
    raise NotImplementedError("TODO 1: window_zero_reason")


def agreement_and_kappa(rater1: list[str], rater2: list[str]) -> dict[str, float]:
    """TODO 2：返回 raw agreement 与 Cohen's kappa（直接调用公共源 kappa.py 也可以）。

    输入须包含至少两类标签，否则 p_e≈1、kappa 无定义（返回 None）。
    """
    raise NotImplementedError("TODO 2: agreement_and_kappa")


def arbitrate(rater1: str, rater2: str, rule: str = "争议升级人工") -> str:
    """TODO 3：按仲裁规则返回最终标签；两人一致时直接返回该标签。"""
    raise NotImplementedError("TODO 3: arbitrate")


def role_mapping_has_no_split(contract: dict[str, Any]) -> bool:
    """TODO 4：检查 §6.12 契约的 time_col/group_col/split_col 是否都为 null。"""
    raise NotImplementedError("TODO 4: role_mapping_has_no_split")
