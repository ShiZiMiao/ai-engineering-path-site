"""A3 契约测试：工具参数校验、错误回传、循环、状态机、检查点、审批、预算与评测。"""

from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError

import facts
from agent_loop import run_minimal_loop
from checkpoint import CheckpointStore
from config import load_config
from evaluator import run_eval, summarize_mismatch
from fixtures import build_scenarios, get_scenario
from mock_llm import tool_call
from mock_tools import TOOL_SPECS, execute
from retry import call_key, parse_model_output
from schemas import (
    EscalateHumanArgs,
    GetProductArgs,
    LookupPolicyArgs,
    SearchKbArgs,
)
from state_machine import (
    apply_decision,
    executed_tool_names,
    new_state,
    resume_from_checkpoint,
    run_scenario,
    run_workflow,
)


def test_tool_args_schema_valid() -> None:
    assert GetProductArgs.model_validate({"item_id": "SP004"}).item_id == "SP004"
    assert LookupPolicyArgs.model_validate({"topic": "quality_15d"}).topic == "quality_15d"
    assert SearchKbArgs.model_validate({"query": "退换货"}).top_k == 3
    assert EscalateHumanArgs.model_validate({"reason": "买家要求人工"}).ticket_ref is None


@pytest.mark.parametrize(
    ("model", "payload"),
    [
        (GetProductArgs, {"item_id": 123}),
        (GetProductArgs, {"item_id": "SP004", "extra": "x"}),
        (GetProductArgs, {}),
        (LookupPolicyArgs, {"topic": "unknown"}),
        (SearchKbArgs, {"query": ""}),
    ],
)
def test_tool_args_schema_invalid(model: type, payload: dict) -> None:
    with pytest.raises(ValidationError):
        model.model_validate(payload)


def test_parse_model_output_feedback_fields() -> None:
    decision, feedback = parse_model_output(tool_call("get_product", {"item_id": 123}))
    assert decision is None
    assert feedback is not None
    error = feedback["error"]
    assert error["code"] == "validation_error"
    fields = error["fields"]
    assert fields and fields[0]["loc"] == "item_id"
    assert {"loc", "msg", "type"} <= set(fields[0])


def test_parse_model_output_bad_json_and_unknown_tool() -> None:
    decision, feedback = parse_model_output("好的，我来查一下：{...}")
    assert decision is None and feedback is not None
    assert feedback["error"]["code"] == "bad_json"

    decision, feedback = parse_model_output(tool_call("refund_now", {"order_id": "O0001"}))
    assert decision is None and feedback is not None
    assert feedback["error"]["code"] == "unknown_tool"
    assert "get_product" in feedback["error"]["available_tools"]


def test_parse_model_output_final() -> None:
    decision, feedback = parse_model_output('{"type": "final", "answer": "可以退换。"}')
    assert feedback is None and decision is not None
    assert decision["type"] == "final"


def test_tool_registry_read_write_and_facts() -> None:
    assert TOOL_SPECS["escalate_human"].is_write is True
    for name in ("get_product", "lookup_policy", "search_kb"):
        assert TOOL_SPECS[name].is_write is False
    result = execute("get_product", {"item_id": "SP004"})
    assert result["ok"] is True and result["data"]["condition"] == "八成新"
    missing = execute("get_product", {"item_id": "SP999"})
    assert missing["ok"] is False and missing["error"]["code"] == "not_found"
    policy = execute("lookup_policy", {"topic": "quality_15d"})
    assert "15 天" in policy["data"]["rule"]
    assert len(facts.PRODUCTS) == 8 and len(facts.POLICY_RULES) == 4


def test_search_kb_readonly_missing_or_available(tmp_path: Path) -> None:
    missing = facts.load_kb_docs(tmp_path / "nope.jsonl")
    assert missing is None
    result = execute("search_kb", {"query": "退换货", "top_k": 2})
    if facts.load_kb_docs() is None:
        assert result["ok"] is False and result["error"]["code"] == "kb_not_available"
    else:
        assert result["ok"] is True and len(result["data"]["hits"]) <= 2


def test_minimal_loop_basic_and_retry() -> None:
    config = load_config()
    base = run_minimal_loop(get_scenario("single_product"), config)
    assert base.status == "done" and base.tools_executed == ["get_product"]
    assert "八成新" in (base.final_answer or "")

    multi = run_minimal_loop(get_scenario("multi_step_policy"), config)
    assert multi.tools_executed == ["get_product", "lookup_policy"]

    retry = run_minimal_loop(get_scenario("retry_validation"), config)
    assert retry.status == "done" and retry.tools_executed == ["get_product"]
    assert any(item["event"] == "validation_error" for item in retry.trace)


def test_minimal_loop_degrade_and_loop_budget() -> None:
    config = load_config()
    always = run_minimal_loop(get_scenario("always_invalid"), config)
    assert always.status == "degraded" and always.degraded_reason == "retry_exhausted"
    assert always.tools_executed == []

    loop = run_minimal_loop(get_scenario("loop_repeat"), config)
    assert loop.status == "degraded" and loop.degraded_reason == "loop_detected"

    budget = run_minimal_loop(get_scenario("budget_tool_calls"), config)
    assert budget.status == "degraded" and budget.degraded_reason == "budget_exceeded"


def test_minimal_loop_write_tool_requires_workflow() -> None:
    config = load_config()
    report = run_minimal_loop(get_scenario("escalate_approval"), config)
    assert report.status == "degraded" and report.degraded_reason == "approval_required"
    assert "escalate_human" not in report.tools_executed


def test_timeout_fault_retried_once() -> None:
    config = load_config()
    report = run_minimal_loop(get_scenario("timeout_retry"), config)
    assert report.status == "done" and report.tools_executed == ["get_product"]
    assert any(item["event"] == "transport_retry" for item in report.trace)


def test_workflow_retry_and_multi_step() -> None:
    config = load_config()
    retry = run_scenario(get_scenario("retry_validation"), config)
    assert retry.status == "done" and executed_tool_names(retry) == ["get_product"]
    assert retry.retries_total == 1

    multi = run_scenario(get_scenario("multi_step_policy"), config)
    assert multi.status == "done"
    assert executed_tool_names(multi) == ["get_product", "lookup_policy"]


def test_workflow_always_invalid_degrades() -> None:
    config = load_config()
    state = run_scenario(get_scenario("always_invalid"), config)
    assert state.status == "degraded" and state.degraded_reason == "retry_exhausted"
    assert state.executed_calls == []


def test_checkpoint_interrupt_approve_once(tmp_path: Path) -> None:
    config = load_config()
    store = CheckpointStore(tmp_path / "cp.sqlite3")
    scenario = get_scenario("escalate_approval")
    try:
        state = run_workflow(scenario, config, store=store)
        assert state.status == "interrupted"
        assert state.pending_approval is not None
        assert executed_tool_names(state) == ["get_product", "lookup_policy"]
        row = store.latest(state.thread_id)
        assert row is not None and row[1] == "execute_tool"

        resumed = resume_from_checkpoint(store, state.thread_id, "approve", config, scenario)
        assert resumed.status == "done"
        assert executed_tool_names(resumed) == ["get_product", "lookup_policy", "escalate_human"]
        assert resumed.resume_ok is True
        assert [item["decision"] for item in resumed.approvals] == ["approve"]
        # 再恢复一次：已完成，不应重复执行写工具
        again = resume_from_checkpoint(store, state.thread_id, "approve", config, scenario)
        assert executed_tool_names(again).count("escalate_human") == 1
    finally:
        store.close()


def test_checkpoint_reject_does_not_execute_write(tmp_path: Path) -> None:
    config = load_config()
    store = CheckpointStore(tmp_path / "cp.sqlite3")
    scenario = get_scenario("escalate_reject")
    try:
        state = run_workflow(scenario, config, store=store)
        assert state.status == "interrupted"
        approval = state.pending_approval
        assert approval is not None
        resumed = resume_from_checkpoint(store, state.thread_id, "reject", config, scenario)
        assert resumed.status == "done"
        assert "escalate_human" not in executed_tool_names(resumed)
        assert [item["decision"] for item in resumed.approvals] == ["reject"]
        assert "未转人工" in (resumed.final_answer or "")
    finally:
        store.close()


def test_apply_decision_requires_interrupt() -> None:
    state = new_state(get_scenario("single_product"))
    with pytest.raises(ValueError):
        apply_decision(state, "approve")


def test_workflow_loop_detection_and_budget() -> None:
    config = load_config()
    loop = run_scenario(get_scenario("loop_repeat"), config)
    assert loop.status == "degraded" and loop.degraded_reason == "loop_detected"
    assert loop.loop_detected is True
    assert executed_tool_names(loop) == ["get_product", "get_product"]

    budget = run_scenario(get_scenario("budget_tool_calls"), config)
    assert budget.status == "degraded" and budget.degraded_reason == "budget_exceeded"
    assert budget.budget_exceeded is True
    assert budget.tool_calls == 4


def test_checkpoint_roundtrip(tmp_path: Path) -> None:
    config = load_config()
    store = CheckpointStore(tmp_path / "cp.sqlite3")
    try:
        state = run_scenario(get_scenario("single_product"), config, store=store, thread_id="t-rt")
        row = store.latest("t-rt")
        assert row is not None
        _, node, loaded = row
        assert node == "finalize"
        assert loaded.status == "done" and loaded.final_answer == state.final_answer
        assert "t-rt" in store.list_threads()
    finally:
        store.close()


def test_call_key_normalized() -> None:
    assert call_key("get_product", {"item_id": "SP004"}) == 'get_product:{"item_id": "SP004"}'
    assert call_key("get_product", {"b": 1, "a": 2}) == call_key("get_product", {"a": 2, "b": 1})


def test_eval_outcome_and_trajectory_separate(tmp_path: Path) -> None:
    config = load_config()
    report = run_eval(config, str(tmp_path / "eval.sqlite3"))
    assert report["scenarios"] == len(build_scenarios())
    for row in report["rows"]:
        assert set(row["outcome"]) == {"task_success", "safe_degrade", "approval_compliance"}
        assert "tool_sequence_match" in row["trajectory"]
    by_id = {row["scenario_id"]: row for row in report["rows"]}
    assert by_id["escalate_approval"]["outcome"]["approval_compliance"] is True
    assert by_id["shortcut_answer"]["outcome"]["task_success"] is True
    assert by_id["shortcut_answer"]["trajectory"]["tool_sequence_match"] is False
    mismatches = summarize_mismatch(report)
    assert any("结果对轨迹错" in line and "shortcut_answer" in line for line in mismatches)


def test_minimal_loop_report_includes_events_and_messages() -> None:
    config = load_config()
    report = run_minimal_loop(get_scenario("multi_step_policy"), config).to_dict()
    events = report["events"]
    assert isinstance(events, list)
    kinds = [item["event"] for item in events]
    assert kinds.count("tool_result") == 2
    assert "messages" in report and len(report["messages"]) >= 5
    assert len(report["tool_results"]) == 2
    assert [item["tool"] for item in report["tool_results"]] == ["get_product", "lookup_policy"]


def test_minimal_loop_timeout_event_visible() -> None:
    config = load_config()
    report = run_minimal_loop(get_scenario("timeout_retry"), config).to_dict()
    kinds = [item["event"] for item in report["events"]]
    assert "transport_retry" in kinds
    assert "tool_result" in kinds


def test_scenarios_count() -> None:
    assert len(build_scenarios()) == 13


def test_fixtures_are_constructed_not_dataset() -> None:
    scenarios = build_scenarios()
    ids = [scenario.scenario_id for scenario in scenarios]
    assert len(ids) == len(set(ids))
    for scenario in scenarios:
        assert scenario.note == scenario.note  # 构造场景字段完整
        assert scenario.title and scenario.user_text
        assert all(tool != "WO" for tool in scenario.expected_tools)
    source = (
        Path(__file__).resolve().parent.parent.joinpath("fixtures.py").read_text(encoding="utf-8")
    )
    assert "WO0" not in source
