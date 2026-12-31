"""b04 练习起点：照 TODO 补函数；tests/test_practice.py 默认逐条 skip。"""

from __future__ import annotations

from typing import Any, Sequence

from registry import FeatureDefinition


def recommend_mode(window_seconds: int) -> str:
    """TODO 1：窗口 <= 6 小时返回 'streaming'，否则返回 'batch'。"""
    raise NotImplementedError("TODO 1: recommend_mode")


def skew_causes() -> list[str]:
    """TODO 2：至少返回三条训练-服务偏差的常见成因关键词。"""
    raise NotImplementedError("TODO 2: skew_causes")


def count_in_window(timestamps: Sequence[int], sample_time: int, window_seconds: int) -> int:
    """TODO 3：统计满足 sample_time - window_seconds < ts <= sample_time 的个数（半开窗口）。"""
    raise NotImplementedError("TODO 3: count_in_window")


def validate_definition(defn: FeatureDefinition) -> list[str]:
    """TODO 4：返回该定义的问题列表；合法定义返回空列表。"""
    raise NotImplementedError("TODO 4: validate_definition")


def pick_snapshot(sample_id: str, snapshots: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """TODO 5：返回预测时快照；缺失时 raise KeyError，不得重算当前特征。"""
    raise NotImplementedError("TODO 5: pick_snapshot")
