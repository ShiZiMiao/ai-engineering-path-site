"""b15 练习起点：照 TODO 补函数；tests/test_practice.py 默认逐条 skip。"""

from __future__ import annotations

from typing import Any, Sequence


def checklist_gaps(items: Sequence[dict[str, Any]]) -> list[dict[str, str]]:
    """TODO 1：清单问题列表：done 缺证据、na 缺原因、pending 未关闭、缺负责人。"""
    raise NotImplementedError("TODO 1: checklist_gaps")


def retro_action_gaps(actions: Sequence[dict[str, Any]]) -> list[dict[str, str]]:
    """TODO 2：行动项问题列表：缺 owner/due/verification、closed 无验证。"""
    raise NotImplementedError("TODO 2: retro_action_gaps")


def claim_gaps(claim: dict[str, Any]) -> list[dict[str, str]]:
    """TODO 3：结论问题列表：缺证据/字段位置/限定/不能说/未验证说明。"""
    raise NotImplementedError("TODO 3: claim_gaps")


def portfolio_gaps(entries: Sequence[dict[str, Any]], story: dict[str, Any]) -> list[dict[str, str]]:
    """TODO 4：作品集问题列表：四入口缺失、缺 path、repo/demo 缺 run_steps、故事缺字段。"""
    raise NotImplementedError("TODO 4: portfolio_gaps")


def combine_status(statuses: Sequence[str]) -> str:
    """TODO 5：按 fail > ok_with_skip > skip > ok 汇总整包状态。"""
    raise NotImplementedError("TODO 5: combine_status")


__all__ = [
    "checklist_gaps",
    "claim_gaps",
    "combine_status",
    "portfolio_gaps",
    "retro_action_gaps",
]
