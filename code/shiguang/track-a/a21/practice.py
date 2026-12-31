"""A21 练习起点：5 个 TODO；tests/test_practice.py 在未实现时自动 skip，实现后按断言校验。

每个函数的输入输出格式写在 docstring 里；只依赖标准库；这些是离线工程练习，
不提供面试结果、招聘结论或就业承诺。规则与 interview_a.py 同源。
"""

from __future__ import annotations

from typing import Any, Sequence


def concept_gaps(concepts: Sequence[dict[str, Any]]) -> list[dict[str, str]]:
    """TODO 1：概念追问问题列表：缺必填字段、topic 未知、过度声称词、未验证缺说明。

    每条问题为 {"id": question_id, "field": 字段名, "reason": 原因码}；规则与 interview_a.check_concepts 同源：
    topic 不在七类 → "invalid_topic"；缺 one_line_conclusion/mechanism/business_landing/pitfall/boundary/source_ref →
    "missing_<字段>"；文本（one_line_conclusion/mechanism/pitfall/boundary）含过度声称词 → "overclaim_marker"；
    status == "unverified" 且缺 unverified_note → "unverified_without_note"。
    正常概念追问返回空列表。
    """
    raise NotImplementedError("TODO 1: concept_gaps")


def scenario_gaps(scenarios: Sequence[dict[str, Any]]) -> list[dict[str, str]]:
    """TODO 2：业务场景问题列表：缺目标/约束/口径/基线/评估/护栏/边界、场景类型未知、过度声称、未验证缺说明。

    规则与 interview_a.check_scenarios 同源：
    scenario_type 不在六类 → "invalid_scenario_type"；
    缺 goal/constraints/metric_definition/baseline/data_label/plan/evaluation/guardrail/risks/boundary →
    "missing_<字段>"；文本（goal/plan/evaluation/boundary）含过度声称词 → "overclaim_marker"；
    status == "unverified" 且缺 unverified_note → "unverified_without_note"。
    正常业务场景返回空列表。
    """
    raise NotImplementedError("TODO 2: scenario_gaps")


def expression_gaps(expressions: Sequence[dict[str, Any]]) -> list[dict[str, str]]:
    """TODO 3：表达问题列表：缺字段、steps 不足或未知或缺必需步骤、红线词、未验证缺说明。

    规则与 interview_a.check_expression 同源：
    缺 ref/conclusion/evidence_or_mechanism/source_ref/limitation/unverified → "missing_<字段>"；
    steps 为空 → "missing_steps"；数量 < 4 → "too_few_steps"；出现非五值步骤名 → "unknown_step"；
    缺 conclusion/mechanism/boundary 之一 → "missing_required_step"；
    文本（conclusion/evidence_or_mechanism/limitation/unverified）含红线词 → "redline_marker"；
    status == "unverified" 且缺 unverified_note → "unverified_without_note"。
    不检查 ref 是否存在；正常表达返回空列表。
    """
    raise NotImplementedError("TODO 3: expression_gaps")


def align_answers(
    concepts: Sequence[dict[str, Any]],
    scenarios: Sequence[dict[str, Any]],
    expressions: Sequence[dict[str, Any]],
) -> list[dict[str, str]]:
    """TODO 4：表达-问题对齐问题列表：表达条目的 ref 为空或在概念/场景夹具中都找不到。

    规则：
    收集所有 question_id（CQ…）与 scenario_id（SQ…）；对每条表达，
    ref 为空或不在集合中 → {"id": answer_id, "field": "ref", "reason": "ref_not_found"}。
    全部对齐返回空列表。
    """
    raise NotImplementedError("TODO 4: align_answers")


def combine_status(statuses: Sequence[str]) -> str:
    """TODO 5：按 fail > ok_with_skip > skip > ok 汇总整包状态。

    与 interview_a.combine_status 同源：
    任一 "fail" → "fail"；任一 "ok_with_skip" → "ok_with_skip"；
    含 "skip" 且另有 "ok" → "ok_with_skip"；只有 "skip" → "skip"；其余 → "ok"。
    """
    raise NotImplementedError("TODO 5: combine_status")


__all__ = [
    "align_answers",
    "combine_status",
    "concept_gaps",
    "expression_gaps",
    "scenario_gaps",
]
