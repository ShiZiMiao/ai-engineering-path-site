"""A19 练习起点：5 个 TODO；tests/test_practice.py 在未实现时自动 skip，实现后按断言校验。

每个函数的输入输出格式写在 docstring 里；只依赖标准库；这些是离线工程练习，
不提供上线结论、招聘结论或就业承诺。
"""

from __future__ import annotations

from typing import Any, Sequence


def checklist_gaps(items: Sequence[dict[str, Any]]) -> list[dict[str, str]]:
    """TODO 1：上线清单问题列表：done 缺证据、na 缺原因、pending 未关闭、缺负责人。

    每条问题为 {"id": item_id, "field": 字段名, "reason": 原因码}；规则与 launch_review.check_checklist 同源：
    status == "pending" → reason "pending_not_closed"；
    status == "done" 且 evidence 为空 → reason "done_without_evidence"；
    status == "na" 且 reason 为空 → reason "na_without_reason"；
    缺 owner → reason "missing_owner"。
    正常清单返回空列表。
    """
    raise NotImplementedError("TODO 1: checklist_gaps")


def retro_action_gaps(actions: Sequence[dict[str, Any]]) -> list[dict[str, str]]:
    """TODO 2：行动项问题列表：缺 owner/due/verification、closed 无验证。

    规则与 launch_review._check_action 同源：
    缺 owner → "missing_owner"；缺 due → "missing_due"；缺 verification → "missing_verification"；
    status == "closed" 且缺 verification → "closed_without_verification"；
    status 不在 open/in_progress/closed → "invalid_status"。
    正常行动项列表返回空列表。
    """
    raise NotImplementedError("TODO 2: retro_action_gaps")


def claim_gaps(claim: dict[str, Any]) -> list[dict[str, str]]:
    """TODO 3：结论问题列表：缺证据/字段位置/限定/不能说/未验证说明。

    规则与 launch_review._check_claim 同源：
    `evidence` 为空或非列表 → "missing_evidence"；
    每条 evidence 缺 artifact 或 locator → "missing_artifact_or_locator"；
    缺 limitation → "missing_limitation"；缺 cannot_say → "missing_cannot_say"；
    status == "unverified" 且缺 unverified_note → "unverified_without_note"。
    返回列表条目的 id 取 claim_id 或 "?"；正常结论返回空列表。
    """
    raise NotImplementedError("TODO 3: claim_gaps")


def portfolio_gaps(entries: Sequence[dict[str, Any]], story: dict[str, Any]) -> list[dict[str, str]]:
    """TODO 4：作品集问题列表：四入口缺失、缺 path、repo/demo 缺 run_steps、故事缺字段。

    规则与 launch_review.check_portfolio 同源：
    四入口固定 slot 为 repo/report/article/demo，缺任一个 → reason "missing_slot"（id 为缺失 slot）；
    每个入口缺 path → "missing_path"；repo/demo 缺 run_steps → "missing_local_run_steps"；
    缺 answers_question → "missing_answers_question"；缺 evidence → "missing_evidence"；
    项目故事缺六段字段（problem_constraints/data_baseline/approach_tradeoff/result_interval/launch_retro/boundary_unverified）
    或边界字段（can_say/cannot_say/unverified）→ "missing_<字段>"。
    正常作品集返回空列表。
    """
    raise NotImplementedError("TODO 4: portfolio_gaps")


def combine_status(statuses: Sequence[str]) -> str:
    """TODO 5：按 fail > ok_with_skip > skip > ok 汇总整包状态。

    与 launch_review.combine_status 同源：
    任一 "fail" → "fail"；任一 "ok_with_skip" → "ok_with_skip"；
    含 "skip" 且另有 "ok" → "ok_with_skip"；只有 "skip" → "skip"；其余 → "ok"。
    """
    raise NotImplementedError("TODO 5: combine_status")


__all__ = [
    "checklist_gaps",
    "claim_gaps",
    "combine_status",
    "portfolio_gaps",
    "retro_action_gaps",
]
