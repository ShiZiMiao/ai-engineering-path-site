"""A3 Agent 与工具调用：命令行入口。

用法：
  python main.py demo-loop
  python main.py demo-retry
  python main.py workflow
  python main.py resume --thread-id t-escalate_approval --decision approve
  python main.py eval
  python main.py trace --thread-id t-escalate_approval

全部离线运行（Mock LLM / Mock Tools，教学桩）；无需 API key、不联网。
"""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path

from agent_loop import run_minimal_loop
from checkpoint import CheckpointStore
from config import checkpoint_db_path, load_config
from evaluator import run_eval, summarize_mismatch
from fixtures import build_scenarios, get_scenario
from state_machine import resume_from_checkpoint, run_workflow
from trajectory import format_trace


def _setup_logging() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")


def _db_path(config: dict[str, object]) -> Path:
    return checkpoint_db_path(config)


def _print_loop(report: dict[str, object]) -> None:
    print(
        f"scenario={report['scenario_id']} status={report['status']} reason={report['degraded_reason']}"
    )
    print(f"tools_executed={report['tools_executed']}")
    print(f"final_answer={report['final_answer']}")
    events = report["events"]
    assert isinstance(events, list)
    for item in events:
        event = item["event"]
        detail = item.get("detail") or {}
        if event == "model_output":
            print(f"  model_output: {detail.get('raw')}")
        elif event == "validation_error":
            feedback = detail.get("feedback", {})
            fields = feedback.get("fields", [])
            code = feedback.get("code", "validation_error")
            print(f"  {code}: code={code} fields={json.dumps(fields, ensure_ascii=False)}")
        elif event == "tool_result":
            print(
                f"  tool_result: tool={item.get('tool')} args={json.dumps(item.get('args'), ensure_ascii=False)} "
                f"ok={detail.get('ok')} result={json.dumps(detail.get('result'), ensure_ascii=False)}"
            )
        elif event == "transport_retry":
            print(
                f"  transport_retry: tool={item.get('tool')} args={json.dumps(item.get('args'), ensure_ascii=False)} "
                f"error={detail.get('error')} action={detail.get('action')}"
            )
        elif event == "degrade":
            print(f"  degrade: reason={detail.get('reason')}")
        elif event == "approval_required":
            print(
                f"  approval_required: tool={item.get('tool')} args={json.dumps(item.get('args'), ensure_ascii=False)}"
            )
        elif event == "final_answer":
            print("  final_answer")
    messages = report["messages"]
    assert isinstance(messages, list)
    print(f"messages（共 {len(messages)} 条）:")
    for index, message in enumerate(messages, start=1):
        print(f"  {index}. [{message['role']}] {message['content']}")
    tool_results = report["tool_results"]
    assert isinstance(tool_results, list)
    print(f"tool_results（共 {len(tool_results)} 条）:")
    for index, item in enumerate(tool_results, start=1):
        print(
            f"  {index}. tool={item['tool']} args={json.dumps(item['args'], ensure_ascii=False)} "
            f"result={json.dumps(item['result'], ensure_ascii=False)}"
        )


def cmd_demo_loop(args: argparse.Namespace) -> int:
    config = load_config()
    scenario = get_scenario(args.scenario)
    report = run_minimal_loop(scenario, config).to_dict()
    print(f"user: {scenario.user_text}")
    _print_loop(report)
    return 0


def cmd_demo_retry(args: argparse.Namespace) -> int:
    config = load_config()
    names = [
        "retry_validation",
        "retry_bad_json",
        "unknown_tool",
        "tool_not_found",
        "always_invalid",
        "timeout_retry",
    ]
    for name in names:
        scenario = get_scenario(name)
        report = run_minimal_loop(scenario, config).to_dict()
        print(f"[{name}] {scenario.title}")
        _print_loop(report)
    print("（构造示例/测试夹具：Mock LLM + Mock Tools，非真实模型/服务）")
    return 0


def cmd_workflow(args: argparse.Namespace) -> int:
    config = load_config()
    scenario = get_scenario(args.scenario)
    store = CheckpointStore(_db_path(config))
    try:
        state = run_workflow(scenario, config, store=store)
        print(f"scenario={scenario.scenario_id} thread_id={state.thread_id} status={state.status}")
        print(f"step={state.step} tool_calls={state.tool_calls} retries={state.retries_total}")
        print(f"degraded_reason={state.degraded_reason}")
        if state.pending_approval:
            print(f"pending_approval={json.dumps(state.pending_approval, ensure_ascii=False)}")
            print(
                f"下一步（批准）：python main.py resume --thread-id {state.thread_id} --decision approve"
            )
            print(
                f"下一步（拒绝）：python main.py resume --thread-id {state.thread_id} --decision reject"
            )
        if state.final_answer:
            print(f"final_answer={state.final_answer}")
        print(format_trace(state.trace))
        for thread_id in store.list_threads()[:5]:
            print(f"checkpoint thread={thread_id}")
    finally:
        store.close()
    return 0


def cmd_resume(args: argparse.Namespace) -> int:
    config = load_config()
    store = CheckpointStore(_db_path(config))
    try:
        row = store.latest(args.thread_id)
        if row is None:
            print(f"没有找到线程 {args.thread_id} 的检查点")
            return 1
        _, _, latest_state = row
        if latest_state.status != "interrupted" or latest_state.pending_approval is None:
            print(
                f"线程 {args.thread_id} 当前 status={latest_state.status}，不在等待人工审批；"
                "本次 resume 没有执行任何动作（检查点保持最近状态）。"
            )
            print(format_trace(latest_state.trace))
            return 1
        scenario = get_scenario(latest_state.scenario)
        state = resume_from_checkpoint(store, args.thread_id, args.decision, config, scenario)
        print(
            f"scenario={scenario.scenario_id} thread_id={state.thread_id} status={state.status} "
            f"resume_count={state.resume_count} resume_ok={state.resume_ok}"
        )
        if state.pending_approval is None and state.approvals:
            print(f"last_approval={json.dumps(state.approvals[-1], ensure_ascii=False)}")
        if state.final_answer:
            print(f"final_answer={state.final_answer}")
        print(format_trace(state.trace))
        return 0
    finally:
        store.close()


def cmd_eval(args: argparse.Namespace) -> int:
    config = load_config()
    report = run_eval(config, str(_db_path(config)))
    print(
        f"scenarios={report['scenarios']} outcome_task_success={report['outcome_task_success']} "
        f"trajectory_tool_sequence_match={report['trajectory_tool_sequence_match']}"
    )
    print("结果评测（outcome）：")
    for row in report["rows"]:
        o = row["outcome"]
        print(
            f"  {row['scenario_id']}: task_success={o['task_success']} "
            f"safe_degrade={o['safe_degrade']} approval_compliance={o['approval_compliance']}"
        )
    print("轨迹评测（trajectory）：")
    for row in report["rows"]:
        t = row["trajectory"]
        print(
            f"  {row['scenario_id']}: tools={t['tools']} expected={t['expected_tools']} "
            f"match={t['tool_sequence_match']} steps={t['step_count']} tool_calls={t['tool_calls']} "
            f"retries={t['retries']} loop={t['loop_detected']} budget={t['budget_exceeded']} "
            f"resume_ok={t['resume_ok']} status={t['status']}"
        )
    for line in summarize_mismatch(report):
        print(f"  {line}")
    print(
        "（构造场景读数：Mock LLM/Mock Tools，教学桩，非真实模型能力；不是 gold 数据集；分表不合成单一总分）"
    )
    return 0


def cmd_trace(args: argparse.Namespace) -> int:
    config = load_config()
    store = CheckpointStore(_db_path(config))
    try:
        row = store.latest(args.thread_id)
        if row is None:
            print(f"没有找到线程 {args.thread_id} 的检查点")
            return 1
        checkpoint_id, node, state = row
        print(f"checkpoint_id={checkpoint_id} node={node} status={state.status}")
        print(format_trace(state.trace))
        return 0
    finally:
        store.close()


def cmd_scenarios(args: argparse.Namespace) -> int:
    for scenario in build_scenarios():
        print(
            f"{scenario.scenario_id}: {scenario.title} | expected_tools={scenario.expected_tools} "
            f"expected_status={scenario.expected_status}"
        )
    print("（构造示例/测试夹具；Mock LLM，非真实模型输出；不是 gold 数据集）")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="A3 Agent 与工具调用")
    sub = parser.add_subparsers(dest="command", required=True)

    loop_parser = sub.add_parser("demo-loop", help="最小工具调用闭环（单场景）")
    loop_parser.add_argument("--scenario", default="single_product")

    sub.add_parser("demo-retry", help="参数校验/坏输出/未知工具/业务错误/降级演示")

    workflow_parser = sub.add_parser("workflow", help="状态化工作流（写工具审批会中断）")
    workflow_parser.add_argument("--scenario", default="escalate_approval")

    resume_parser = sub.add_parser("resume", help="从检查点恢复并应用人工审批结果")
    resume_parser.add_argument("--thread-id", required=True)
    resume_parser.add_argument("--decision", choices=("approve", "reject"), required=True)

    sub.add_parser("eval", help="构造场景的结果评测 vs 轨迹评测")

    trace_parser = sub.add_parser("trace", help="查看某线程最近检查点的轨迹")
    trace_parser.add_argument("--thread-id", required=True)

    sub.add_parser("scenarios", help="列出构造场景（测试夹具）")
    return parser


def main(argv: list[str] | None = None) -> int:
    _setup_logging()
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "demo-loop":
        return cmd_demo_loop(args)
    if args.command == "demo-retry":
        return cmd_demo_retry(args)
    if args.command == "workflow":
        return cmd_workflow(args)
    if args.command == "resume":
        return cmd_resume(args)
    if args.command == "eval":
        return cmd_eval(args)
    if args.command == "trace":
        return cmd_trace(args)
    if args.command == "scenarios":
        return cmd_scenarios(args)
    parser.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
