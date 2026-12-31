"""A19 上线、复盘与作品集离线 CLI（静态 JSON 测试夹具）。

子命令：checklist / retro / claims / portfolio / summary / check。
夹具是静态 JSON 测试夹具/构造示例，不是数据集、不是平台上线记录/用户反馈/招聘材料，
不进入案例圣经；示例参数不是平台流程或招聘标准；不联网、不调用任何平台 API。
退出码：0 仅当 status="ok"；1 ok_with_skip/skip/fail；2 参数/输入/夹具错误（stderr error:）。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import launch_review

BASE = Path(__file__).resolve().parent

FIXTURES = BASE / "fixtures"
STAGE_DEFAULT = {
    "checklist": "launch_plan_ok.json",
    "retro": "retro_ok.json",
    "claims": "claims_ok.json",
    "portfolio": "portfolio_ok.json",
}


def _input_error(message: str) -> int:
    print(f"error: {message}", file=sys.stderr)
    return 2


def run_stage_command(stage: str, fixture: str | None, fixtures: str | None, out: str | None) -> int:
    cwd = Path.cwd()
    try:
        if fixture:
            path = launch_review._resolve(fixture, cwd)
        elif fixtures:
            path = launch_review._resolve(fixtures, cwd) / STAGE_DEFAULT[stage]
        else:
            path = FIXTURES / STAGE_DEFAULT[stage]
        payload = launch_review.run_stage(stage, path)
    except launch_review.InputError as exc:
        return _input_error(str(exc))
    launch_review._emit(payload, out)
    return launch_review._exit_for(payload["status"])


def run_summary_command(fixtures: str | None, out: str | None) -> int:
    cwd = Path.cwd()
    try:
        fixtures_dir = launch_review._resolve(fixtures, cwd) if fixtures else FIXTURES
        payload = launch_review.run_summary(fixtures_dir)
    except launch_review.InputError as exc:
        return _input_error(str(exc))
    launch_review._emit(payload, out)
    return launch_review._exit_for(payload["status"])


def cmd_check() -> int:
    """离线文本/结构 + 小段行为检查，逐项打印 [PASS]/[FAIL]。"""
    checks: list[tuple[str, bool, str]] = []

    def add(name: str, ok: bool, detail: str) -> None:
        checks.append((name, ok, detail))

    def load(name: str) -> dict[str, Any]:
        return json.loads((FIXTURES / name).read_text(encoding="utf-8"))

    plan_ok = launch_review.check_checklist(load("launch_plan_ok.json"))
    add("checklist_ok", plan_ok["status"] == "ok" and not plan_ok["failed"], "normal checklist passes")
    plan_bad = launch_review.check_checklist(load("launch_plan_bad.json"))
    bad_reasons = {f["reason"] for f in plan_bad["failed"]}
    add(
        "checklist_bad",
        plan_bad["status"] == "fail"
        and {"done_without_evidence", "na_without_reason", "pending_not_closed"} <= bad_reasons,
        "bad checklist blocked",
    )
    retro_ok = launch_review.check_retro(load("retro_ok.json"))
    add("retro_ok", retro_ok["status"] == "ok" and not retro_ok["failed"], "normal retro passes")
    retro_bad = launch_review.check_retro(load("retro_bad.json"))
    retro_reasons = {f["reason"] for f in retro_bad["failed"]}
    add(
        "retro_bad",
        retro_bad["status"] == "fail" and {"missing_limitation", "closed_without_verification"} <= retro_reasons,
        "bad retro blocked",
    )
    claims_ok = launch_review.check_claims(load("claims_ok.json"))
    add(
        "claims_skip",
        claims_ok["status"] == "ok_with_skip" and len(claims_ok["skipped"]) == 1,
        "unverified claim counted as skip",
    )
    claims_bad = launch_review.check_claims(load("claims_bad.json"))
    claim_reasons = {f["reason"] for f in claims_bad["failed"]}
    add(
        "claims_bad",
        claims_bad["status"] == "fail"
        and {"missing_evidence", "missing_limitation", "unverified_without_note"} <= claim_reasons,
        "bad claims blocked",
    )
    portfolio_ok = launch_review.check_portfolio(load("portfolio_ok.json"))
    add(
        "portfolio_ok",
        portfolio_ok["status"] == "ok" and portfolio_ok["passed"] == 4,
        "four entry slots complete",
    )
    portfolio_bad = launch_review.check_portfolio(load("portfolio_bad.json"))
    port_reasons = {f["reason"] for f in portfolio_bad["failed"]}
    add(
        "portfolio_bad",
        portfolio_bad["status"] == "fail"
        and {"missing_slot", "missing_local_run_steps", "missing_approach_tradeoff"} <= port_reasons,
        "bad portfolio blocked",
    )
    summary_ok = launch_review.run_summary(FIXTURES)
    add(
        "summary_rule",
        summary_ok["status"] == "ok_with_skip"
        and summary_ok["stages"] == {"checklist": "ok", "retro": "ok", "claims": "ok_with_skip", "portfolio": "ok"},
        "summary combines stage statuses",
    )
    add(
        "combine_order",
        launch_review.combine_status(["ok", "fail", "ok_with_skip"]) == "fail"
        and launch_review.combine_status(["skip", "ok"]) == "ok_with_skip"
        and launch_review.combine_status(["skip"]) == "skip",
        "fail > ok_with_skip > skip > ok",
    )
    add(
        "no_seed",
        "GEN_SEED" not in (BASE / "launch_review.py").read_text(encoding="utf-8")
        and "random" not in (BASE / "launch_review.py").read_text(encoding="utf-8"),
        "static fixtures, no runtime generation",
    )
    artifacts = BASE / "artifacts"
    required = (
        "README.md",
        "data_card.md",
        "eval_report.md",
        "release_record.md",
        "rollback_plan.md",
        "monitoring.md",
        "compliance_register.md",
        "feedback_summary.md",
        "launch_record.md",
        "retro.md",
    )
    add(
        "artifacts_present",
        all((artifacts / name).is_file() for name in required),
        "artifact files exist for evidence locators",
    )
    bad = launch_review.evidence_problem("artifacts/no_such_file.md#x")
    bad_anchor = launch_review.evidence_problem("artifacts/eval_report.md#no_such_anchor")
    add(
        "evidence_problem",
        bad == "artifact_not_found" and bad_anchor == "locator_not_found",
        "missing file or anchor rejected",
    )
    passed = sum(1 for _, ok, _ in checks if ok)
    for name, ok, detail in checks:
        print(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}")
    print(f"check 汇总：{passed}/{len(checks)} 通过")
    print(
        "A19 check：离线文本/结构 + 小段行为检查（清单、复盘、证据链、作品集、汇总规则）；不是模型评测、上线结论、招聘结论或合规审计。"
    )
    return 0 if passed == len(checks) else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="A19 上线、复盘与作品集离线检查（测试夹具，不是数据集）")
    sub = parser.add_subparsers(dest="command", required=True)
    for name, desc in [
        ("checklist", "上线清单检查"),
        ("retro", "上线复盘与行动项检查"),
        ("claims", "结论/证据链检查"),
        ("portfolio", "作品集四入口与项目故事检查"),
        ("summary", "四阶段汇总"),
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
