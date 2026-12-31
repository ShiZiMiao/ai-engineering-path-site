"""b17 练习起点：照 TODO 补函数；tests/test_practice.py 默认逐条 skip。"""

from __future__ import annotations

from typing import Any, Sequence


def concept_gaps(concepts: Sequence[dict[str, Any]]) -> list[dict[str, str]]:
    """TODO 1：概念追问问题列表：缺必填字段、topic 未知、过度声称词、unverified 缺说明。"""
    raise NotImplementedError("TODO 1: concept_gaps")


def scenario_gaps(scenarios: Sequence[dict[str, Any]]) -> list[dict[str, str]]:
    """TODO 2：业务场景问题列表：缺必填字段、scenario_type 未知、过度声称词、unverified 缺说明。"""
    raise NotImplementedError("TODO 2: scenario_gaps")


def expression_gaps(expressions: Sequence[dict[str, Any]]) -> list[dict[str, str]]:
    """TODO 3：表达问题列表：缺必填字段、steps 不足/未知步骤/缺必需步骤、红线词、unverified 缺说明。"""
    raise NotImplementedError("TODO 3: expression_gaps")


def align_answers(
    concepts: Sequence[dict[str, Any]], scenarios: Sequence[dict[str, Any]], expressions: Sequence[dict[str, Any]]
) -> list[dict[str, str]]:
    """TODO 4：表达对齐问题列表：ref 为空（missing_ref）或 ref 不在概念/场景 id 中（ref_not_found）。"""
    raise NotImplementedError("TODO 4: align_answers")


def combine_status(statuses: Sequence[str]) -> str:
    """TODO 5：按 fail > ok_with_skip > skip > ok 汇总整包状态。"""
    raise NotImplementedError("TODO 5: combine_status")


__all__ = [
    "align_answers",
    "combine_status",
    "concept_gaps",
    "expression_gaps",
    "scenario_gaps",
]
