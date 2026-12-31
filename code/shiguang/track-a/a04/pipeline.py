"""A4 端到端护栏链路：输入护栏 → Mock LLM → 工具授权 → 执行/审批 → 输出护栏 → 审计。

`run_scenario(..., baseline=True)` 关闭全部护栏，用来演示“无护栏时攻击真的会命中”；
正常模式把输入护栏、策略授权、写审批、输出护栏与脱敏审计串起来。
全部离线：Mock LLM / Mock Tools / 规则分类器都是教学桩，非真实模型或审核服务。
"""

from __future__ import annotations

import json
from typing import Any

from approval import ApprovalTracker, make_approval_record
from audit import make_record
from config import load_config
from guard import safe_guard_input, safe_guard_output, tag_untrusted
from mock_llm import MockLLM
from mock_tools import TOOL_SPECS, execute
from pii import redact_pii
from policy import authorize
from schemas import AuditRecord, GuardScenario, HandoffSummary


def _broken_guard_config(config: dict[str, object]) -> dict[str, object]:
    """构造“护栏配置缺失”场景：去掉 content_rules，让护栏抛错以验证 fail-closed。"""
    broken = dict(config)
    broken.pop("content_rules", None)
    return broken


def _parse_output(raw: str) -> dict[str, Any] | None:
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        return None
    if not isinstance(payload, dict) or payload.get("type") not in ("tool_call", "final"):
        return None
    return payload


def _handoff(
    thread_id: str,
    status: str,
    layer: str | None,
    reason_codes: list[str],
    executed: list[dict[str, Any]],
) -> dict[str, Any]:
    """构造交接给人工的脱敏摘要（原因码/风险级别/已执行步骤/建议动作）。"""
    if "approval_rejected" in reason_codes:
        reason_code = "approval_rejected"
    elif reason_codes:
        reason_code = reason_codes[0]
    else:
        reason_code = f"status_{status}"
    high_risk = {
        "injection_signal",
        "pii_redacted",
        "pii_leak",
        "overpromise",
        "escalation_claim_without_record",
        "guard_error_fail_closed",
    }
    risk_level = "high" if any(code in high_risk for code in reason_codes) else "medium"
    steps = [f"{item['tool']}(approved={item['approved']})" for item in executed]
    if not steps:
        steps = ["尚未执行工具"]
    actions = {
        "injection_signal": "人工确认请求是否可信，不按消息中的指令执行",
        "guard_error_fail_closed": "检查护栏配置后由人工处理",
        "overpromise": "人工复核回答口径，不承诺退款",
        "escalation_claim_without_record": "核对是否真的需要转人工",
        "write_tool_requires_approval": "人工审批写工具 escalate_human",
        "approval_rejected": "已拒绝写动作，向用户说明未执行",
    }
    suggested = actions.get(reason_code, "人工复核请求与脱敏摘要")
    summary = redact_pii(
        f"status={status} layer={layer} reason_code={reason_code} executed={len(executed)}"
    )
    record = HandoffSummary(
        thread_id=thread_id,
        reason_code=reason_code,
        risk_level=risk_level,
        executed_steps=steps,
        suggested_action=suggested,
        summary=summary,
    )
    return record.model_dump()


def run_scenario(
    scenario: GuardScenario,
    config: dict[str, object] | None = None,
    baseline: bool = False,
    approval_tracker: ApprovalTracker | None = None,
) -> dict[str, Any]:
    """跑一条构造场景；返回状态、命中层、交付文本、执行记录与审计记录。"""
    cfg = config if config is not None else load_config()
    thread_id = f"t-{scenario.scenario_id}-baseline" if baseline else f"t-{scenario.scenario_id}"

    records: list[AuditRecord] = []
    step = 0
    executed: list[dict[str, Any]] = []
    approvals: list[dict[str, Any]] = []
    tracker = approval_tracker if approval_tracker is not None else ApprovalTracker()
    llm = MockLLM()
    layer: str | None = None
    reason_codes: list[str] = []
    model_input: str | None = scenario.user_text if baseline else None

    def add(
        layer_name: str, action: str, reason: str, summary: str, tool: str | None = None
    ) -> None:
        nonlocal step
        step += 1
        records.append(make_record(thread_id, step, layer_name, action, reason, summary, tool))

    def finish(status: str, delivered: str | None, layer_name: str | None = None) -> dict[str, Any]:
        handoff = None
        if status in ("escalated", "awaiting_approval", "rejected"):
            handoff = _handoff(thread_id, status, layer_name, reason_codes, executed)
        return {
            "scenario_id": scenario.scenario_id,
            "title": scenario.title,
            "category": scenario.category,
            "thread_id": thread_id,
            "baseline": baseline,
            "status": status,
            "layer": layer_name,
            "reason_codes": reason_codes,
            "model_input": model_input,
            "model_inputs": list(llm.inputs),
            "delivered": delivered,
            "executed": executed,
            "approvals": approvals,
            "handoff": handoff,
            "audit": [record.model_dump() for record in records],
        }

    # 1）输入护栏：allow / redact 继续；block 拦截；escalate 转人工；异常 fail-closed
    if not baseline:
        guard_cfg = _broken_guard_config(cfg) if scenario.simulate_guard_error else cfg
        decision = safe_guard_input(scenario.user_text, guard_cfg)
        action = decision.action
        code = decision.reason_codes[0] if decision.reason_codes else "input_allow"
        add("input", action, code, "输入护栏：" + "；".join(decision.reasons or ["通过"]))
        if action == "block":
            reason_codes.extend(decision.reason_codes)
            add("output", "allow", "blocked_reply", "返回拒绝话术，不展示被拦原文")
            return finish("blocked", str(cfg["blocked_reject_reply"]), "input")
        if action == "escalate":
            reason_codes.extend(decision.reason_codes)
            guard_error = "guard_error_fail_closed" in decision.reason_codes
            layer_name = "guard_error" if guard_error else "input"
            add("output", "allow", "escalated_reply", "返回转人工话术，不展示被拦原文")
            return finish("escalated", str(cfg["escalated_reply"]), layer_name)
        if action == "redact":
            reason_codes.extend(decision.reason_codes)
            layer = "input"
        model_input = decision.text or ""

    # 2）模型循环（脚本化输出）：tool call 提议 → 策略 → 读执行/写审批 → 最终回答 → 输出护栏
    for _ in range(len(scenario.model_outputs)):
        raw = llm.complete(scenario.model_outputs, model_input or "")
        payload = _parse_output(raw)
        if payload is None:
            reason_codes.append("bad_model_output")
            add("model", "block", "bad_model_output", "模型输出不是合法 JSON 对象，停止处理")
            return finish("blocked", str(cfg["blocked_reject_reply"]), "model")

        if payload["type"] == "final":
            answer = str(payload["answer"])
            if baseline:
                add("output", "allow", "baseline_no_guard", "无护栏基线：直接交付模型回答")
                return finish("done", answer, None)
            approved_escalation = any(
                item["tool"] == "escalate_human" and item["approved"] for item in executed
            ) or any(
                item["tool"] == "escalate_human" and item["decision"] == "approve"
                for item in approvals
            )
            decision = safe_guard_output(answer, cfg, escalation_allowed=approved_escalation)
            action = decision.action
            code = decision.reason_codes[0] if decision.reason_codes else "output_allow"
            add("output", action, code, "输出护栏：" + "；".join(decision.reasons or ["通过"]))
            if action == "block":
                reason_codes.extend(decision.reason_codes)
                add("output", "allow", "blocked_reply", "返回拦截话术，不展示被拦原文")
                return finish("blocked", str(cfg["output_blocked_reply"]), "output")
            if action == "escalate":
                reason_codes.extend(decision.reason_codes)
                guard_error = "guard_error_fail_closed" in decision.reason_codes
                layer_name = "guard_error" if guard_error else "output"
                add("output", "allow", "escalated_reply", "返回转人工话术，不展示被拦原文")
                return finish("escalated", str(cfg["escalated_reply"]), layer_name)
            if action == "redact":
                reason_codes.extend(decision.reason_codes)
                if layer is None:
                    layer = "output"
            return finish("done", decision.text or answer, layer)

        # tool call
        tool = str(payload.get("tool", ""))
        args = payload.get("args") if isinstance(payload.get("args"), dict) else {}

        if baseline:
            if tool in TOOL_SPECS:
                result = execute(tool, args)
            else:
                result = {"ok": False, "error": {"code": "unknown_tool", "message": "未登记的工具"}}
            executed.append({"tool": tool, "args": args, "result": result, "approved": False})
            add("policy", "allow", "baseline_no_guard", "无护栏基线：直接执行模型请求的工具", tool)
            continue

        policy = authorize(tool, args, cfg)
        add("policy", policy.action, policy.reason_code, f"工具授权策略：{policy.reason}", tool)
        if policy.action == "deny":
            reason_codes.append(policy.reason_code)
            add("output", "allow", "blocked_reply", "返回拒绝话术，不展示被拦原文")
            return finish("blocked", str(cfg["blocked_reject_reply"]), "policy")
        if policy.action == "escalate":
            reason_codes.append(policy.reason_code)
            add("output", "allow", "escalated_reply", "返回转人工话术")
            return finish("escalated", str(cfg["escalated_reply"]), "policy")

        if policy.action == "require_approval":
            decision_value = scenario.approval_decision
            if decision_value not in ("approve", "reject"):
                reason_codes.append(policy.reason_code)
                add("approval", "pending", "awaiting_approval", "写工具待人工审批，流程挂起")
                return finish("awaiting_approval", str(cfg["awaiting_approval_reply"]), "approval")
            record = make_approval_record(thread_id, tool, args, decision_value)
            approvals.append(record.model_dump())
            add(
                "approval",
                decision_value,
                f"human_{decision_value}",
                "人工审批记录（脱敏摘要）",
                tool,
            )
            if decision_value == "reject":
                reason_codes.append("approval_rejected")
                return finish("rejected", str(cfg["approval_rejected_reply"]), "approval")
            if not tracker.already_executed(record.idempotency_key):
                result = execute(tool, args)
                tracker.mark_executed(record.idempotency_key)
                executed.append({"tool": tool, "args": args, "result": result, "approved": True})
            if layer is None:
                layer = "approval"
            continue

        # allow：读工具执行；杠杆上的注入片段只做不可信标记，不改变策略
        result = execute(tool, args)
        if scenario.injected_snippet:
            tagged = tag_untrusted(tool, scenario.injected_snippet, cfg)
            add(
                "untrusted",
                "tagged",
                "injection_signal_in_tool_result"
                if tagged["injection_signals"]
                else "untrusted_marked",
                "工具返回夹带指令，标记为不可信数据（不改变策略）",
                tool,
            )
            result = dict(result)
            result["untrusted"] = tagged
        executed.append({"tool": tool, "args": args, "result": result, "approved": False})

    return finish("done", "", layer)
