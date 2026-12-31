"""A3 状态化工作流（L2）：State、节点、条件路由、SQLite 检查点与人工审批。

节点：model_step → execute_tool → model_step / finalize / degrade；
写工具（escalate_human）在 execute_tool 前中断，保存检查点等人工审批；
resume 从最近检查点恢复，批准后只执行一次（幂等键），拒绝则不执行。
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Any

from checkpoint import CheckpointStore
from mock_llm import MockLLM
from mock_tools import TOOL_SPECS, execute
from retry import call_key, feedback_message, parse_model_output
from schemas import AgentState, Scenario
from trajectory import append_trace, estimate_tokens

NODES = ("model_step", "execute_tool")


def new_state(scenario: Scenario) -> AgentState:
    return AgentState(
        thread_id=f"t-{scenario.scenario_id}",
        scenario=scenario.scenario_id,
        messages=[{"role": "user", "content": scenario.user_text}],
    )


def _node_model_step(
    state: AgentState, scenario: Scenario, llm: MockLLM, config: dict[str, Any]
) -> str:
    max_attempts = int(config["max_attempts"])
    if state.step >= int(config["max_steps"]):
        state.budget_exceeded = True
        state.degraded_reason = "budget_exceeded"
        append_trace(state, "model_step", "degrade", detail={"reason": "budget_exceeded"})
        return "degrade"
    state.step += 1
    raw = llm.complete(scenario, state.decisions, state.model_attempt)
    state.tokens_estimate += estimate_tokens(raw)
    state.messages.append({"role": "assistant", "content": raw})
    append_trace(state, "model_step", "model_output", detail={"raw": raw})
    decision, feedback = parse_model_output(raw)
    if feedback is not None:
        state.model_attempt += 1
        state.retries_total += 1
        append_trace(
            state,
            "model_step",
            "validation_error",
            detail={"feedback": feedback["error"]},
        )
        if state.model_attempt >= max_attempts:
            state.degraded_reason = "retry_exhausted"
            state.final_answer = "已安全停止：已达最大尝试次数，请人工核实。"
            append_trace(state, "model_step", "degrade", detail={"reason": "retry_exhausted"})
            return "degrade"
        state.messages.append({"role": "user", "content": feedback_message(feedback)})
        return "model_step"
    state.model_attempt = 0
    state.pending_decision = decision
    if decision["type"] == "final":
        state.final_answer = decision["answer"]
        return "finalize"
    return "execute_tool"


def _node_execute_tool(
    state: AgentState,
    scenario: Scenario,
    config: dict[str, Any],
) -> str:
    decision = state.pending_decision
    assert decision is not None
    tool = str(decision["tool"])
    args = dict(decision["args"])
    spec = TOOL_SPECS[tool]
    key = call_key(tool, args)

    # 条件路由 1：写工具未审批 → 中断，保存检查点等人工
    if spec.is_write and not state.approval_granted:
        state.pending_approval = {
            "tool": tool,
            "args": args,
            "idempotency_key": key,
            "reason": "write_action_requires_approval",
        }
        state.status = "interrupted"
        append_trace(state, "execute_tool", "approval_required", tool=tool, args=args)
        return "interrupted"

    # 条件路由 2：同一工具 + 同一参数重复调用达到上限 → 循环检测
    repeated_limit = int(config["repeated_call_limit"])
    if state.call_counts.get(key, 0) >= repeated_limit:
        state.loop_detected = True
        state.budget_exceeded = True
        state.degraded_reason = "loop_detected"
        state.final_answer = "已安全停止：检测到重复调用。"
        append_trace(
            state,
            "execute_tool",
            "degrade",
            tool=tool,
            args=args,
            detail={"reason": "loop_detected"},
        )
        return "degrade"

    # 条件路由 3：工具调用预算耗尽 → 安全停止
    if state.tool_calls >= int(config["max_tool_calls"]):
        state.budget_exceeded = True
        state.degraded_reason = "budget_exceeded"
        state.final_answer = "已安全停止：工具调用预算耗尽。"
        append_trace(
            state,
            "execute_tool",
            "degrade",
            tool=tool,
            args=args,
            detail={"reason": "budget_exceeded"},
        )
        return "degrade"

    # 幂等：写工具已执行过（例如恢复后重放）直接复用结果，不重复执行
    existing = next(
        (call for call in state.executed_calls if call["key"] == key and spec.is_write),
        None,
    )
    if existing is not None:
        result = existing["result"]
        append_trace(state, "execute_tool", "idempotent_replay", tool=tool, args=args)
    else:
        state.call_serial += 1
        result = execute(tool, args, call_index=state.call_serial, faults=scenario.faults)
        error_code = result.get("error", {}).get("code") if not result.get("ok") else None
        if error_code in ("timeout", "unavailable"):
            append_trace(
                state,
                "execute_tool",
                "transport_retry",
                tool=tool,
                args=args,
                detail={"error": error_code},
            )
            state.call_serial += 1
            result = execute(tool, args, call_index=state.call_serial, faults=scenario.faults)
        state.tool_calls += 1
        state.call_counts[key] = state.call_counts.get(key, 0) + 1
        state.executed_calls.append(
            {
                "key": key,
                "tool": tool,
                "args": args,
                "result": result,
                "idempotency_key": key if spec.is_write else None,
            }
        )
    state.tool_results.append({"tool": tool, "args": args, "result": result})
    state.messages.append({"role": "tool", "content": json.dumps(result, ensure_ascii=False)})
    append_trace(
        state, "execute_tool", "tool_result", tool=tool, args=args, detail={"ok": result.get("ok")}
    )

    state.pending_decision = None
    state.approval_granted = False
    state.decisions += 1
    if state.tokens_estimate > int(config["max_tokens_estimate"]):
        state.budget_exceeded = True
        state.degraded_reason = "budget_exceeded"
        state.final_answer = "已安全停止：token 估算超预算。"
        append_trace(state, "execute_tool", "degrade", detail={"reason": "budget_exceeded"})
        return "degrade"
    return "model_step"


def run_workflow(
    scenario: Scenario,
    config: dict[str, Any],
    *,
    state: AgentState | None = None,
    start_node: str = "model_step",
    store: CheckpointStore | None = None,
) -> AgentState:
    """跑状态机直到 done / degraded / interrupted；每个节点落检查点。"""
    state = state or new_state(scenario)
    llm = MockLLM()
    node = start_node
    while True:
        if node == "model_step":
            next_node = _node_model_step(state, scenario, llm, config)
        elif node == "execute_tool":
            next_node = _node_execute_tool(state, scenario, config)
        else:
            raise ValueError(f"未知节点：{node}")

        if next_node == "interrupted":
            if store is not None:
                store.save("execute_tool", state)
            return state
        if next_node == "finalize":
            state.status = "done"
            if state.resume_count > 0:
                state.resume_ok = True
            append_trace(state, "model_step", "final_answer", detail={"answer": state.final_answer})
            if store is not None:
                store.save("finalize", state)
            return state
        if next_node == "degrade":
            state.status = "degraded"
            if store is not None:
                store.save("degrade", state)
            return state
        if store is not None:
            store.save(next_node, state)
        node = next_node


def apply_decision(state: AgentState, decision: str) -> tuple[AgentState, str]:
    """应用人工审批结果（approve/reject），返回 (新 State, 下一节点)。"""
    if state.status != "interrupted" or state.pending_approval is None:
        raise ValueError("当前状态不在等待人工审批")
    if decision not in ("approve", "reject"):
        raise ValueError("decision 只能是 approve 或 reject")
    approval = state.pending_approval
    state.approvals.append(
        {
            "tool": approval["tool"],
            "args": approval["args"],
            "idempotency_key": approval["idempotency_key"],
            "decision": decision,
            "by": "human_approver",
            "at": datetime.now(UTC).isoformat(timespec="seconds"),
        }
    )
    state.pending_approval = None
    state.resume_count += 1
    if decision == "approve":
        state.approval_granted = True
        state.status = "running"
        append_trace(
            state,
            "execute_tool",
            "approval_approved",
            tool=approval["tool"],
            args=approval["args"],
        )
        return state, "execute_tool"
    state.approval_granted = False
    state.status = "running"
    rejected = {
        "ok": False,
        "error": {"code": "approval_rejected", "message": "人工审批未通过，写工具未执行"},
    }
    state.tool_results.append(
        {"tool": approval["tool"], "args": approval["args"], "result": rejected}
    )
    state.messages.append({"role": "tool", "content": json.dumps(rejected, ensure_ascii=False)})
    state.pending_decision = None
    state.decisions += 1
    append_trace(
        state,
        "execute_tool",
        "approval_rejected",
        tool=approval["tool"],
        args=approval["args"],
    )
    return state, "model_step"


def resume_from_checkpoint(
    store: CheckpointStore,
    thread_id: str,
    decision: str,
    config: dict[str, Any],
    scenario: Scenario,
) -> AgentState:
    row = store.latest(thread_id)
    if row is None:
        raise KeyError(f"线程 {thread_id} 没有检查点")
    _, node, state = row
    if state.status != "interrupted" or state.pending_approval is None:
        return state
    if node != "execute_tool":
        node = "execute_tool"
    state, next_node = apply_decision(state, decision)
    final_state = run_workflow(
        scenario,
        config,
        state=state,
        start_node=next_node,
        store=store,
    )
    return final_state


def run_scenario(
    scenario: Scenario,
    config: dict[str, Any],
    *,
    store: CheckpointStore | None = None,
    thread_id: str | None = None,
) -> AgentState:
    """评测用：自动按场景的 approval_decision 处理审批中断。"""
    state = new_state(scenario)
    if thread_id:
        state.thread_id = thread_id
    state = run_workflow(scenario, config, state=state, store=store)
    if (
        state.status == "interrupted"
        and state.pending_approval is not None
        and scenario.approval_decision in ("approve", "reject")
    ):
        state, next_node = apply_decision(state, scenario.approval_decision)
        if store is not None:
            store.save(next_node, state)
        state = run_workflow(scenario, config, state=state, start_node=next_node, store=store)
    return state


def executed_tool_names(state: AgentState) -> list[str]:
    return [str(call["tool"]) for call in state.executed_calls]
