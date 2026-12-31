"""A12 练习起点：照 TODO 补函数；tests/test_practice.py 默认逐条 skip。"""

from __future__ import annotations

from typing import Any


def pick_main_guardrail(task_type: str) -> dict[str, str]:
    """TODO 1：为 rag / agent / classification / ranking 返回 main、guardrail 与 reason（构造示例说明）。"""
    raise NotImplementedError("TODO 1: pick_main_guardrail")


def missing_protocol_fields(protocol: dict[str, Any]) -> list[str]:
    """TODO 2：返回构造评测协议缺失的关键字段名（评测集版本、切分、seed、主指标与护栏、切片与样本量、区间、成本与延迟、复跑命令）。"""
    raise NotImplementedError("TODO 2: missing_protocol_fields")


def classify_check(example: str) -> str:
    """TODO 3：把例子（pytest 断言 / A11 数据测试 / A2 dev 检索读数 / A3 Mock 场景轨迹 / 固定评测集回归）归为软件测试、数据测试、模型评测、软件回归测试、模型能力回归评测之一。"""
    raise NotImplementedError("TODO 3: classify_check")


def regression_decision(baseline: float, candidate: float, tolerance: float = 0.0) -> str:
    """TODO 4：候选低于基线超过容差返回 'fail'，否则返回 'pass'（模型能力回归门禁口径）。"""
    raise NotImplementedError("TODO 4: regression_decision")
