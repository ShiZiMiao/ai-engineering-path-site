"""A20 练习起点：5 个 TODO；tests/test_practice.py 在未实现时自动 skip，实现后按断言校验。

每个函数的输入输出格式写在 docstring 里；只依赖标准库；这些是离线工程练习，
不提供招聘结论、面试结果或就业承诺。
"""

from __future__ import annotations

from typing import Any, Sequence


def bullet_gaps(bullets: Sequence[dict[str, Any]]) -> list[dict[str, str]]:
    """TODO 1：简历条目问题列表：缺四件套、缺字段、角色边界不清、过度声称、未验证缺说明。

    每条问题为 {"id": bullet_id, "field": 字段名, "reason": 原因码}；规则与 resume_story.check_bullets 同源：
    缺 baseline → "missing_baseline"；缺 metric_definition → "missing_metric_definition"；
    缺 window → "missing_window"；缺 evidence → "missing_evidence"；
    缺 role/scope/action/result/limitation → "missing_<字段>"；
    role 含角色夸大词 → "role_overclaim"；result 含过度声称词 → "overclaim_marker"；
    status == "unverified" 且缺 unverified_note → "unverified_without_note"。
    不因缺区间判问题；正常条目返回空列表。
    """
    raise NotImplementedError("TODO 1: bullet_gaps")


def star_gaps(stars: Sequence[dict[str, Any]]) -> list[dict[str, str]]:
    """TODO 2：STAR 问题列表：缺 S/T/A/R、缺证据、R 缺限定、角色不清、1 分钟版不一致。

    规则与 resume_story.check_star 同源：
    缺 situation/task/action/result → "missing_<字段>"；
    缺 role/evidence/result_conclusion/can_say/cannot_say/unverified → "missing_<字段>"；
    缺 one_minute 或其中字段 → "missing_one_minute" / "missing_one_minute_<字段>"；
    one_minute.result_conclusion 与完整版 result_conclusion 不同 → "short_version_mismatch"；
    role 含角色夸大词 → "role_overclaim"；result 含过度声称词 → "overclaim_marker"。
    不检查 Learning；正常 STAR 返回空列表。
    """
    raise NotImplementedError("TODO 2: star_gaps")


def followup_gaps(followups: Sequence[dict[str, Any]]) -> list[dict[str, str]]:
    """TODO 3：追问问题列表：缺证据、缺限定、类别未知、答非所问、未验证缺说明。

    规则与 resume_story.check_followups 同源：
    category 不在九类 → "invalid_category"；question_topic 不在九类 → "invalid_question_topic"；
    question_topic 与 category 不同 → "topic_mismatch"；
    缺 bullet_ref/answer/limitation → "missing_<字段>"；缺 evidence → "missing_evidence"；
    status == "unverified" 且缺 unverified_note → "unverified_without_note"。
    正常追问返回空列表。
    """
    raise NotImplementedError("TODO 3: followup_gaps")


def align_followups(bullets: Sequence[dict[str, Any]], followups: Sequence[dict[str, Any]]) -> list[dict[str, str]]:
    """TODO 4：追问-条目对齐问题列表：追问的 bullet_ref 不存在，或证据与条目证据没有交集。

    规则：
    followup.bullet_ref 不在 bullet_id 集合（或为空） → {"id": followup_id, "field": "bullet_ref", "reason": "bullet_ref_not_found"}；
    在 bullet_ref 能找到对应条目时，把追问 evidence 的 (artifact, locator) 集合与条目的 evidence 集合比较，
    若两者没有任何一条相同 → {"id": followup_id, "field": "evidence", "reason": "evidence_not_in_bullet"}；
    bullet_ref 找不到时不再比较证据。
    全部对齐返回空列表。
    """
    raise NotImplementedError("TODO 4: align_followups")


def combine_status(statuses: Sequence[str]) -> str:
    """TODO 5：按 fail > ok_with_skip > skip > ok 汇总整包状态。

    与 resume_story.combine_status 同源：
    任一 "fail" → "fail"；任一 "ok_with_skip" → "ok_with_skip"；
    含 "skip" 且另有 "ok" → "ok_with_skip"；只有 "skip" → "skip"；其余 → "ok"。
    """
    raise NotImplementedError("TODO 5: combine_status")


__all__ = [
    "align_followups",
    "bullet_gaps",
    "combine_status",
    "followup_gaps",
    "star_gaps",
]
