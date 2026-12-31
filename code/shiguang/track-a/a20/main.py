"""A20 简历与项目讲述离线 CLI（静态 JSON 测试夹具）。

子命令：bullets / star / followups / summary / check。
夹具是静态 JSON 测试夹具/构造示例，不是数据集、不是招聘材料/面试记录，
不进入案例圣经；示例参数不是招聘标准或公司流程；不联网、不调用任何平台 API。
退出码：0 仅当 status="ok"；1 ok_with_skip/skip/fail；2 参数/输入/夹具错误（stderr error:）。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import resume_story

BASE = Path(__file__).resolve().parent
FIXTURES = BASE / "fixtures"
STAGE_DEFAULT = {
    "bullets": "resume_ok.json",
    "star": "star_ok.json",
    "followups": "followups_ok.json",
}


def _input_error(message: str) -> int:
    print(f"error: {message}", file=sys.stderr)
    return 2


def run_stage_command(stage: str, fixture: str | None, fixtures: str | None, out: str | None) -> int:
    cwd = Path.cwd()
    try:
        if fixture:
            path = resume_story._resolve(fixture, cwd)
        elif fixtures:
            path = resume_story._resolve(fixtures, cwd) / STAGE_DEFAULT[stage]
        else:
            path = FIXTURES / STAGE_DEFAULT[stage]
        payload = resume_story.run_stage(stage, path)
    except resume_story.InputError as exc:
        return _input_error(str(exc))
    resume_story._emit(payload, out)
    return resume_story._exit_for(payload["status"])


def run_summary_command(fixtures: str | None, out: str | None) -> int:
    cwd = Path.cwd()
    try:
        fixtures_dir = resume_story._resolve(fixtures, cwd) if fixtures else FIXTURES
        payload = resume_story.run_summary(fixtures_dir)
    except resume_story.InputError as exc:
        return _input_error(str(exc))
    resume_story._emit(payload, out)
    return resume_story._exit_for(payload["status"])


def cmd_check() -> int:
    """离线文本/结构 + 小段行为检查，逐项打印 [PASS]/[FAIL]。"""
    checks: list[tuple[str, bool, str]] = []

    def add(name: str, ok: bool, detail: str) -> None:
        checks.append((name, ok, detail))

    def load(name: str) -> dict[str, Any]:
        return json.loads((FIXTURES / name).read_text(encoding="utf-8"))

    bullets_ok = resume_story.check_bullets(load("resume_ok.json"))
    add(
        "bullets_ok",
        bullets_ok["status"] == "ok_with_skip" and bullets_ok["passed"] == 2 and len(bullets_ok["skipped"]) == 1,
        "normal bullets: 2 verified + 1 unverified skip",
    )
    bullets_bad = resume_story.check_bullets(load("resume_bad.json"))
    bad_reasons = {f["reason"] for f in bullets_bad["failed"]}
    add(
        "bullets_bad",
        bullets_bad["status"] == "fail"
        and {"missing_baseline", "overclaim_marker", "role_overclaim", "missing_limitation"} <= bad_reasons,
        "bad bullets blocked",
    )
    star_ok_res = resume_story.check_star(load("star_ok.json"))
    add("star_ok", star_ok_res["status"] == "ok" and not star_ok_res["failed"], "normal STAR passes")
    star_bad_res = resume_story.check_star(load("star_bad.json"))
    star_reasons = {f["reason"] for f in star_bad_res["failed"]}
    add(
        "star_bad",
        star_bad_res["status"] == "fail"
        and {"missing_situation", "missing_result", "short_version_mismatch", "artifact_not_found"} <= star_reasons,
        "bad STAR blocked",
    )
    followups_ok = resume_story.check_followups(load("followups_ok.json"))
    add(
        "followups_ok",
        followups_ok["status"] == "ok_with_skip" and followups_ok["passed"] == 4 and len(followups_ok["skipped"]) == 1,
        "normal followups: 4 answered/partial + 1 unverified skip",
    )
    followups_bad = resume_story.check_followups(load("followups_bad.json"))
    fq_reasons = {f["reason"] for f in followups_bad["failed"]}
    add(
        "followups_bad",
        followups_bad["status"] == "fail"
        and {"invalid_category", "topic_mismatch", "unverified_without_note", "artifact_not_found"} <= fq_reasons,
        "bad followups blocked",
    )
    summary = resume_story.run_summary(FIXTURES)
    add(
        "summary_rule",
        summary["status"] == "ok_with_skip"
        and summary["stages"] == {"bullets": "ok_with_skip", "star": "ok", "followups": "ok_with_skip"},
        "summary combines stage statuses",
    )
    add(
        "combine_order",
        resume_story.combine_status(["ok", "fail", "ok_with_skip"]) == "fail"
        and resume_story.combine_status(["skip", "ok"]) == "ok_with_skip"
        and resume_story.combine_status(["skip"]) == "skip",
        "fail > ok_with_skip > skip > ok",
    )
    source = (BASE / "resume_story.py").read_text(encoding="utf-8")
    add(
        "no_seed",
        "GEN_SEED" not in source and "random" not in source,
        "static fixtures, no runtime generation",
    )
    bad_file = resume_story.evidence_problem("artifacts/no_such_file.md", "#x")
    bad_anchor = resume_story.evidence_problem("artifacts/eval_report.md", "#no_such_anchor")
    add(
        "evidence_problem",
        bad_file == "artifact_not_found" and bad_anchor == "locator_not_found",
        "missing file or anchor rejected",
    )
    passed = sum(1 for _, ok, _ in checks if ok)
    for name, ok, detail in checks:
        print(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}")
    print(f"check 汇总：{passed}/{len(checks)} 通过")
    print(
        "A20 check：离线文本/结构 + 小段行为检查（条目、STAR、追问、汇总规则）；"
        "不是模型评测、招聘结论、面试结果或录用结论。"
    )
    return 0 if passed == len(checks) else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="A20 简历与项目讲述离线检查（测试夹具，不是数据集）")
    sub = parser.add_subparsers(dest="command", required=True)
    for name, desc in [
        ("bullets", "简历项目条目与量化四件套检查"),
        ("star", "STAR 项目讲述检查"),
        ("followups", "常见追问与证据对齐检查"),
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
