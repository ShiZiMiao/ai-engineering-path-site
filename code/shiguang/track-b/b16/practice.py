"""b16 练习起点：照 TODO 补函数；tests/test_practice.py 默认逐条 skip。"""

from __future__ import annotations

from typing import Any, Sequence


def bullet_gaps(bullets: Sequence[dict[str, Any]]) -> list[dict[str, str]]:
    """TODO 1：条目问题列表：缺四件套（基线/口径版本/时间窗/证据指针）、角色夸大、过度声称。

    不因缺区间判问题；不检查 Learning。
    """
    raise NotImplementedError("TODO 1: bullet_gaps")


def star_gaps(stars: Sequence[dict[str, Any]]) -> list[dict[str, str]]:
    """TODO 2：STAR 问题列表：缺 S/T/A/R、缺证据指针、角色/边界缺失、两版不一致。"""
    raise NotImplementedError("TODO 2: star_gaps")


def followup_gaps(followups: Sequence[dict[str, Any]]) -> list[dict[str, str]]:
    """TODO 3：追问问题列表：缺证据、缺限定、答非所问（答案为空）、unverified 缺说明、类别未知。"""
    raise NotImplementedError("TODO 3: followup_gaps")


def align_followups(bullets: Sequence[dict[str, Any]], followups: Sequence[dict[str, Any]]) -> list[dict[str, str]]:
    """TODO 4：追问未对齐问题列表：缺证据（missing_evidence），或证据指针不在 bullet_ref 对应条目的 evidence 中（evidence_not_in_bullets）。"""
    raise NotImplementedError("TODO 4: align_followups")


def combine_status(statuses: Sequence[str]) -> str:
    """TODO 5：按 fail > ok_with_skip > skip > ok 汇总整包状态。"""
    raise NotImplementedError("TODO 5: combine_status")


__all__ = [
    "align_followups",
    "bullet_gaps",
    "combine_status",
    "followup_gaps",
    "star_gaps",
]
