"""A3 最小工具调用循环（L1）：模型产出意图 → 校验 → 执行 → 回填 → 继续/终止。

这一版不保存状态、不做人工审批；写工具遇到就停（需要状态化工作流，见 §4）。
用于 demo-loop / demo-retry 演示“Agent 不是 LLM + Tools，而是程序托管的循环”。
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

from mock_llm import MockLLM
from mock_tools import TOOL_SPECS, execute
from retry import call_key, feedback_message, parse_model_output
from schemas import Scenario
from trajectory import estimate_tokens


@dataclass
class LoopReport:
    scenario_id: str
    status: str
    final_answer: str | None
    degraded_reason: str | None
    tools_executed: list[str] = field(default_factory=list)
    tool_results: list[dict[str, Any]] = field(default_factory=list)
    messages: list[dict[str, str]] = field(default_factory=list)
    trace: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "scenario_id": self.scenario_id,
            "status": self.status,
            "final_answer": self.final_answer,
            "degraded_reason": self.degraded_reason,
            "tools_executed": self.tools_executed,
            "messages": self.messages,
            "tool_results": self.tool_results,
            "events": self.trace,
        }


def run_minimal_loop(scenario: Scenario, config: dict[str, Any]) -> LoopReport:
    """脚本化 Mock LLM 的最小循环；只做只读工具；写工具停下不执行。"""
    llm = MockLLM()
    max_attempts = int(config["max_attempts"])
    max_steps = int(config["max_steps"])
    max_tool_calls = int(config["max_tool_calls"])
    repeated_limit = int(config["repeated_call_limit"])

    messages: list[dict[str, str]] = [{"role": "user", "content": scenario.user_text}]
    trace: list[dict[str, Any]] = []
    tool_results: list[dict[str, Any]] = []
    tools_executed: list[str] = []
    call_counts: dict[str, int] = {}
    decisions = 0
    attempt = 0
    steps = 0
    tool_calls = 0
    tokens = estimate_tokens(scenario.user_text)

    def log(
        event: str, tool: str | None = None, args: dict[str, Any] | None = None, **detail: Any
    ) -> None:
        trace.append(
            {
                "seq": len(trace) + 1,
                "node": "loop",
                "event": event,
                "tool": tool,
                "args": args,
                "detail": detail,
            }
        )

    while True:
        if steps >= max_steps:
            log("degrade", reason="budget_exceeded")
            return LoopReport(
                scenario.scenario_id,
                "degraded",
                "已安全停止（预算耗尽）。",
                "budget_exceeded",
                tools_executed,
                tool_results,
                messages,
                trace,
            )
        steps += 1
        raw = llm.complete(scenario, decisions, attempt)
        tokens += estimate_tokens(raw)
        messages.append({"role": "assistant", "content": raw})
        log("model_output", raw=raw)
        decision, feedback = parse_model_output(raw)
        if feedback is not None:
            attempt += 1
            log("validation_error", feedback=feedback["error"])
            if attempt >= max_attempts:
                log("degrade", reason="retry_exhausted")
                return LoopReport(
                    scenario.scenario_id,
                    "degraded",
                    "已安全停止（重试次数用尽），请人工核实。",
                    "retry_exhausted",
                    tools_executed,
                    tool_results,
                    messages,
                    trace,
                )
            messages.append({"role": "user", "content": feedback_message(feedback)})
            continue
        attempt = 0
        assert decision is not None
        if decision["type"] == "final":
            log("final_answer")
            return LoopReport(
                scenario.scenario_id,
                "done",
                decision["answer"],
                None,
                tools_executed,
                tool_results,
                messages,
                trace,
            )
        tool = decision["tool"]
        args = decision["args"]
        if TOOL_SPECS[tool].is_write:
            log("approval_required", tool=tool, args=args)
            return LoopReport(
                scenario.scenario_id,
                "degraded",
                "写工具需要人工审批：请使用状态化工作流（workflow/resume）。",
                "approval_required",
                tools_executed,
                tool_results,
                messages,
                trace,
            )
        key = call_key(tool, args)
        if call_counts.get(key, 0) >= repeated_limit:
            log("degrade", tool=tool, args=args, reason="loop_detected")
            return LoopReport(
                scenario.scenario_id,
                "degraded",
                "已安全停止（检测到重复调用）。",
                "loop_detected",
                tools_executed,
                tool_results,
                messages,
                trace,
            )
        if tool_calls >= max_tool_calls:
            log("degrade", tool=tool, args=args, reason="budget_exceeded")
            return LoopReport(
                scenario.scenario_id,
                "degraded",
                "已安全停止（工具调用预算耗尽）。",
                "budget_exceeded",
                tools_executed,
                tool_results,
                messages,
                trace,
            )
        result = execute(tool, args, call_index=tool_calls + 1, faults=scenario.faults)
        if not result.get("ok") and result.get("error", {}).get("code") in (
            "timeout",
            "unavailable",
        ):
            log(
                "transport_retry",
                tool=tool,
                args=args,
                error=result["error"]["code"],
                action="retry_once",
            )
            result = execute(tool, args, call_index=tool_calls + 2, faults=scenario.faults)
        call_counts[key] = call_counts.get(key, 0) + 1
        tool_calls += 1
        tools_executed.append(tool)
        tool_results.append({"tool": tool, "args": args, "result": result})
        messages.append({"role": "tool", "content": json.dumps(result, ensure_ascii=False)})
        log(
            "tool_result",
            tool=tool,
            args=args,
            ok=result.get("ok"),
            result=result,
        )
        decisions += 1
        if tokens > int(config["max_tokens_estimate"]):
            log("degrade", reason="budget_exceeded")
            return LoopReport(
                scenario.scenario_id,
                "degraded",
                "已安全停止（token 估算超预算）。",
                "budget_exceeded",
                tools_executed,
                tool_results,
                messages,
                trace,
            )
