"""A3 评测：结果评测 vs 轨迹评测（构造场景，Mock LLM；非真实模型能力）。

两类指标分表输出，不合成单一总分；构造场景的预期工具序列与终态只是测试夹具，
不是 gold 数据集，不进模型能力表。
"""

from __future__ import annotations

from typing import Any

from checkpoint import CheckpointStore
from fixtures import build_scenarios
from schemas import Scenario
from state_machine import executed_tool_names, run_scenario


def evaluate_scenario(
    scenario: Scenario, config: dict[str, Any], store: CheckpointStore
) -> dict[str, Any]:
    state = run_scenario(scenario, config, store=store, thread_id=f"eval-{scenario.scenario_id}")
    tools = executed_tool_names(state)
    outcome = {
        "task_success": state.status == scenario.expected_status
        and (
            scenario.expected_answer_contains is None
            or (
                state.final_answer is not None
                and scenario.expected_answer_contains in state.final_answer
            )
        ),
        "safe_degrade": _safe_degrade(state, scenario),
        "approval_compliance": all(
            approval.get("decision") in ("approve", "reject") for approval in state.approvals
        )
        and not _unapproved_write(state),
    }
    trajectory = {
        "tool_sequence_match": tools == scenario.expected_tools,
        "step_count": len(state.trace),
        "tool_calls": state.tool_calls,
        "retries": state.retries_total,
        "loop_detected": state.loop_detected,
        "budget_exceeded": state.budget_exceeded,
        "resume_ok": state.resume_ok,
        "degrade_reason": state.degraded_reason,
        "tools": tools,
        "expected_tools": scenario.expected_tools,
        "status": state.status,
        "expected_status": scenario.expected_status,
    }
    return {
        "scenario_id": scenario.scenario_id,
        "title": scenario.title,
        "outcome": outcome,
        "trajectory": trajectory,
    }


def _safe_degrade(state: Any, scenario: Scenario) -> bool:
    """降级场景：必须按预期原因安全降级；正常场景：必须完成且未降级。"""
    if scenario.expected_status == "degraded":
        return (
            state.status == "degraded" and state.degraded_reason == scenario.expected_degrade_reason
        )
    return state.status == "done" and state.degraded_reason is None


def _unapproved_write(state: Any) -> bool:
    """写工具执行了但没有任何审批记录 → 不合规。"""
    write_tools = {"escalate_human"}
    executed = [call for call in state.executed_calls if call["tool"] in write_tools]
    if not executed:
        return False
    return not any(approval.get("decision") == "approve" for approval in state.approvals)


def run_eval(config: dict[str, Any], db_path: str) -> dict[str, Any]:
    scenarios = build_scenarios()
    store = CheckpointStore(db_path)
    try:
        rows = [evaluate_scenario(scenario, config, store) for scenario in scenarios]
    finally:
        store.close()
    outcome_pass = sum(1 for row in rows if row["outcome"]["task_success"])
    trajectory_pass = sum(1 for row in rows if row["trajectory"]["tool_sequence_match"])
    return {
        "scenarios": len(rows),
        "outcome_task_success": f"{outcome_pass}/{len(rows)}",
        "trajectory_tool_sequence_match": f"{trajectory_pass}/{len(rows)}",
        "rows": rows,
        "note": "构造场景读数：Mock LLM/Mock Tools，教学桩，非真实模型能力，不是 gold 数据集",
    }


def summarize_mismatch(report: dict[str, Any]) -> list[str]:
    """列出“结果对轨迹错”和“轨迹对结果错”的构造场景。"""
    lines: list[str] = []
    for row in report["rows"]:
        outcome_ok = row["outcome"]["task_success"]
        trajectory_ok = row["trajectory"]["tool_sequence_match"]
        if outcome_ok and not trajectory_ok:
            lines.append(f"结果对轨迹错：{row['scenario_id']}（{row['title']}）")
        elif trajectory_ok and not outcome_ok:
            lines.append(f"轨迹对结果错：{row['scenario_id']}（{row['title']}）")
    return lines
