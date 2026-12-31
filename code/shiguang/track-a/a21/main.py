"""A21 面试：本方向八股与业务场景 离线 CLI（静态 JSON 夹具）。

子命令：concepts / scenarios / expression / summary / check。
夹具是静态 JSON 测试夹具/构造示例，不是数据集、不是题库、不是公司面经，
不进入案例圣经；示例参数不是面试评分标准或公司流程；不联网、不调用任何平台 API。
退出码：0 仅当 status="ok"；1 ok_with_skip/skip/fail；2 参数/输入/夹具错误（stderr error:）。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import interview_a

BASE = Path(__file__).resolve().parent
FIXTURES = BASE / "fixtures"
STAGE_DEFAULT = {
    "concepts": "concepts_ok.json",
    "scenarios": "scenarios_ok.json",
    "expression": "expression_ok.json",
}


def _input_error(message: str) -> int:
    print(f"error: {message}", file=sys.stderr)
    return 2


def run_stage_command(stage: str, fixture: str | None, fixtures: str | None, out: str | None) -> int:
    cwd = Path.cwd()
    try:
        if fixture:
            path = interview_a._resolve(fixture, cwd)
        elif fixtures:
            path = interview_a._resolve(fixtures, cwd) / STAGE_DEFAULT[stage]
        else:
            path = FIXTURES / STAGE_DEFAULT[stage]
        payload = interview_a.run_stage(stage, path)
    except interview_a.InputError as exc:
        return _input_error(str(exc))
    interview_a._emit(payload, out)
    return interview_a._exit_for(payload["status"])


def run_summary_command(fixtures: str | None, out: str | None) -> int:
    cwd = Path.cwd()
    try:
        fixtures_dir = interview_a._resolve(fixtures, cwd) if fixtures else FIXTURES
        payload = interview_a.run_summary(fixtures_dir)
    except interview_a.InputError as exc:
        return _input_error(str(exc))
    interview_a._emit(payload, out)
    return interview_a._exit_for(payload["status"])


def cmd_check() -> int:
    """离线文本/结构 + 小段行为检查，逐项打印 [PASS]/[FAIL]。"""
    checks: list[tuple[str, bool, str]] = []

    def add(name: str, ok: bool, detail: str) -> None:
        checks.append((name, ok, detail))

    def load(name: str) -> dict[str, Any]:
        return json.loads((FIXTURES / name).read_text(encoding="utf-8"))

    concepts_ok = interview_a.check_concepts(load("concepts_ok.json"))
    add(
        "concepts_ok",
        concepts_ok["status"] == "ok_with_skip" and concepts_ok["passed"] == 2 and len(concepts_ok["skipped"]) == 1,
        "normal concepts: 2 answered + 1 unverified skip",
    )
    concepts_bad = interview_a.check_concepts(load("concepts_bad.json"))
    concept_reasons = {f["reason"] for f in concepts_bad["failed"]}
    add(
        "concepts_bad",
        concepts_bad["status"] == "fail"
        and {"invalid_topic", "missing_one_line_conclusion", "overclaim_marker", "unverified_without_note"}
        <= concept_reasons,
        "bad concepts blocked",
    )
    scenarios_ok = interview_a.check_scenarios(load("scenarios_ok.json"))
    add(
        "scenarios_ok",
        scenarios_ok["status"] == "ok" and scenarios_ok["passed"] == 2 and not scenarios_ok["failed"],
        "normal scenarios pass",
    )
    scenarios_bad = interview_a.check_scenarios(load("scenarios_bad.json"))
    scenario_reasons = {f["reason"] for f in scenarios_bad["failed"]}
    add(
        "scenarios_bad",
        scenarios_bad["status"] == "fail"
        and {"invalid_scenario_type", "missing_goal", "overclaim_marker", "unverified_without_note"}
        <= scenario_reasons,
        "bad scenarios blocked",
    )
    expression_ok = interview_a.check_expression(load("expression_ok.json"))
    add(
        "expression_ok",
        expression_ok["status"] == "ok_with_skip"
        and expression_ok["passed"] == 2
        and len(expression_ok["skipped"]) == 1,
        "normal expression: 2 answered + 1 unverified skip",
    )
    expression_bad = interview_a.check_expression(load("expression_bad.json"))
    exp_reasons = {f["reason"] for f in expression_bad["failed"]}
    add(
        "expression_bad",
        expression_bad["status"] == "fail"
        and {"missing_ref", "too_few_steps", "unknown_step", "redline_marker", "unverified_without_note"} <= exp_reasons
        and "ref_not_found" not in exp_reasons,
        "bad expression blocked; ref_not_found not checked by default",
    )
    summary = interview_a.run_summary(FIXTURES)
    add(
        "summary_rule",
        summary["status"] == "ok_with_skip"
        and summary["stages"] == {"concepts": "ok_with_skip", "scenarios": "ok", "expression": "ok_with_skip"},
        "summary combines stage statuses",
    )
    add(
        "combine_order",
        interview_a.combine_status(["ok", "fail", "ok_with_skip"]) == "fail"
        and interview_a.combine_status(["skip", "ok"]) == "ok_with_skip"
        and interview_a.combine_status(["skip"]) == "skip",
        "fail > ok_with_skip > skip > ok",
    )
    source = (BASE / "interview_a.py").read_text(encoding="utf-8")
    add(
        "no_seed",
        "GEN_SEED" not in source and "random" not in source,
        "static fixtures, no runtime generation",
    )
    passed = sum(1 for _, ok, _ in checks if ok)
    for name, ok, detail in checks:
        print(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}")
    print(f"check 汇总：{passed}/{len(checks)} 通过")
    print(
        "A21 check：离线文本/结构 + 小段行为检查（概念、场景、表达、汇总规则）；"
        "不是模型评测、面试结果、招聘结论或录用结论。"
    )
    return 0 if passed == len(checks) else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="A21 面试：本方向八股与业务场景 离线检查（测试夹具，不是题库）")
    sub = parser.add_subparsers(dest="command", required=True)
    for name, desc in [
        ("concepts", "本方向核心概念追问检查"),
        ("scenarios", "业务场景题检查"),
        ("expression", "表达与模拟回答检查"),
        ("summary", "三阶段汇总"),
    ]:
        p = sub.add_parser(name, help=desc)
        p.add_argument("--fixture", default=None, help="单个夹具文件（相对路径按调用者 cwd 解析）")
        p.add_argument("--fixtures", default=None, help="夹具目录（相对路径按调用者 cwd 解析）")
        p.add_argument("--out", default=None, help="写入路径")
    sub.add_parser("check", help="离线文本/结构 + 小段行为检查")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "check":
        return cmd_check()
    if args.command == "summary":
        return run_summary_command(args.fixtures, args.out)
    if args.command in STAGE_DEFAULT:
        return run_stage_command(args.command, args.fixture, args.fixtures, args.out)
    return 2


if __name__ == "__main__":
    sys.exit(main())
