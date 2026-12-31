"""B2 练习起点：照 TODO 补函数；tests/test_practice.py 默认逐条 skip。"""

from __future__ import annotations

from typing import Any


def pick_metrics(task_type: str) -> dict[str, str]:
    """TODO 1：返回 main/guardrail 两个指标名，并说明为什么（返回 dict 含 main、guardrail、reason）。"""
    raise NotImplementedError("TODO 1: pick_metrics")


def report_missing_fields(report: dict[str, Any]) -> list[str]:
    """TODO 2：返回构造评估报告缺失的关键字段名列表（版本/切分/切片/区间/基线/延迟/命令）。"""
    raise NotImplementedError("TODO 2: report_missing_fields")


def split_has_leakage(rows: list[dict[str, Any]]) -> bool:
    """TODO 3：若同一 group 或同一 id 跨 split 出现，返回 True。"""
    raise NotImplementedError("TODO 3: split_has_leakage")


def regression_gate(baseline: float, candidate: float, tolerance: float = 0.0) -> str:
    """TODO 4：候选低于基线超过容差返回 'fail'，否则返回 'pass'。"""
    raise NotImplementedError("TODO 4: regression_gate")
