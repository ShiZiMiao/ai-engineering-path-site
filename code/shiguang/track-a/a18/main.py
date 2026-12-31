"""A18 增长侧离线演练 CLI：data / cases / run / defects / rollout / check。

所有输入来自本目录 `fixtures/` 或 `data/` 的合成测试夹具，不联网、不调用真实埋点 SDK/
分析平台/工单/灰度平台/监控服务，不 import A17 或 A11–A16 目录。
状态与退出码：`ok` 退 0；`fail`/`hold`/`rollback`/阻断退 1；参数/输入/契约错误退 2。
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path
from typing import Any

BASE = Path(__file__).resolve().parent
FIXTURES = BASE / "fixtures"
DATA = BASE / "data"
OUT = BASE / "out"

EXAMPLE_NOTICE = (
    "测试夹具，不是数据集、不是平台真实埋点日志/用户反馈/增长读数；"
    "阈值、SLA、切片下限、灰度比例与护栏阈值为示例参数，不是平台规则或 SLO"
)

DEFECT_COPIES: dict[str, tuple[str, str]] = {
    "rollout_guardrail_breach.json": (
        "rollback",
        "guardrail_breached:error_rate",
    ),
    "rollout_data_quality_bad.json": ("hold", "data_quality_issue"),
    "rollout_bad_threshold.json": ("hold", "missing_guardrail_observation"),
    "rollout_bad_stage.json": ("error", "unknown_stage"),
}

EXIT_CODES = {"ok": 0, "fail": 1, "hold": 1, "rollback": 1, "skip": 1, "ok_with_skip": 1, "error": 2}


def exit_code_for(status: str) -> int:
    return EXIT_CODES.get(status, 2)


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _print_json(payload: dict[str, Any]) -> None:
    print(json.dumps(payload, ensure_ascii=False, indent=2))


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def cmd_data() -> int:
    import data

    summary = data.generate()
    _print_json(summary)
    return 0


def evaluate_rollout_fixture(fixture_path: Path) -> dict[str, Any]:
    """读取放量夹具并给出决策与记录字段；未知阶段/字段缺少按契约错误返回。"""
    import rollout

    try:
        manifest = json.loads(fixture_path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError) as exc:
        return {"status": "error", "error": f"fixture_unreadable: {exc}", "example_notice": EXAMPLE_NOTICE}

    stage_name = manifest.get("stage")
    stage = rollout.stage_by_name(stage_name) if isinstance(stage_name, str) else None
    if stage is None:
        return {
            "status": "error",
            "fixture": fixture_path.name,
            "stage": stage_name,
            "reasons": ["unknown_stage"],
            "error": f"unknown stage: {stage_name}",
            "note": "阶段名须为 rollout.STAGES 中的教学示例阶段（stage_1/stage_2/stage_3）",
            "example_notice": EXAMPLE_NOTICE,
            "_effective_status": "error",
        }

    quality = manifest.get("data_quality") or {}
    quality_ok = bool(quality.get("ok"))
    decision, reasons = rollout.rollout_decision(
        quality_ok,
        manifest.get("observed"),
        manifest.get("thresholds"),
        manifest.get("primary_ok"),
    )
    record = rollout.rollback_record(
        decision,
        stage,
        str(manifest.get("version", "a18-v0.2")),
        str(manifest.get("previous_version", "a18-v0.1")),
        reasons,
    )
    status = "ok" if decision == "expand" else ("hold" if decision == "hold" else "rollback")
    return {
        "status": "ok" if decision == "expand" else "fail",
        "fixture": fixture_path.name,
        "decision": decision,
        "reasons": reasons,
        "data_quality": quality,
        "stage": stage,
        "record": record,
        "note": "决策输出只到 expand/hold/rollback + 原因码 + 记录字段；不实现发布门与哈希链",
        "example_notice": EXAMPLE_NOTICE,
        "_effective_status": status,
    }


def cmd_run(out_dir: Path | None = None) -> int:
    import data
    import feedback
    import metrics
    import rollout
    import tracking

    target = Path(out_dir) if out_dir else OUT / "run"
    try:
        events = _load_jsonl(DATA / "events.jsonl")
        feedback_records = _load_jsonl(DATA / "feedback.jsonl")
        sellers = json.loads((DATA / "sellers.json").read_text(encoding="utf-8"))
        exposures = _load_jsonl(DATA / "exposures.jsonl")
    except FileNotFoundError as exc:
        _print_json({"status": "error", "error": f"missing data file: {exc} (run `python main.py data` first)"})
        return 2

    now = data.BASE_TIME + 80 * 3600
    processed = tracking.process_events(events, now=now)
    quality = tracking.quality_flags(processed)
    funnel = metrics.funnel_metrics(processed["accepted"], {"window_start": data.BASE_TIME})
    closure = feedback.closure_summary(feedback_records, now=now)
    exposure_summary = rollout.summarize_exposures(exposures, len(sellers))

    try:
        rollout_fixture = json.loads((FIXTURES / "rollout_ok.json").read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError) as exc:
        _print_json({"status": "error", "error": f"missing rollout fixture: {exc}"})
        return 2
    decision, reasons = rollout.rollout_decision(
        bool((rollout_fixture.get("data_quality") or {}).get("ok")),
        rollout_fixture.get("observed"),
        rollout_fixture.get("thresholds"),
        rollout_fixture.get("primary_ok"),
    )

    ok = (not quality["has_quality_issue"]) and closure["valid"] and decision == "expand"
    summary = {
        "status": "ok" if ok else "fail",
        "events": processed["counts"],
        "quality": quality,
        "funnel": funnel,
        "rates": {
            "decision_rate": funnel["steps"][1]["rate_from_first"] if len(funnel["steps"]) > 1 else None,
            "publish_rate": funnel["steps"][2]["rate_from_first"] if len(funnel["steps"]) > 2 else None,
        },
        "feedback": {
            "total": closure["total"],
            "by_status": closure["by_status"],
            "terminal_count": closure["terminal_count"],
            "closure_rate": closure["closure_rate"],
            "unclosed_ids": closure["unclosed_ids"],
            "overdue_open": closure["overdue_open"],
            "merged": closure["merged"],
            "valid": closure["valid"],
        },
        "exposures": exposure_summary,
        "rollout": {"decision": decision, "reasons": reasons},
        "note": "看板读数是构造夹具算术，不等于因果或增长；分阶段灰度不是 A/B 实验",
        "example_notice": EXAMPLE_NOTICE,
    }
    _write_json(target / "summary.json", summary)
    _print_json(summary)
    return exit_code_for(summary["status"])


def prepare_defects(out_dir: Path | None = None) -> dict[str, str]:
    target = Path(out_dir) if out_dir else OUT / "defects"
    target.mkdir(parents=True, exist_ok=True)
    copied: dict[str, str] = {}
    for name in DEFECT_COPIES:
        source = FIXTURES / name
        dest = target / name
        shutil.copy2(source, dest)
        copied[name] = str(dest)
    return copied


def cmd_defects(out_dir: Path | None = None) -> int:
    copied = prepare_defects(out_dir)
    results: dict[str, Any] = {}
    all_matched = True
    for name, (expected_status, expected_reason) in DEFECT_COPIES.items():
        result = evaluate_rollout_fixture(Path(copied[name]))
        matched = result.get("_effective_status") == expected_status and expected_reason in result.get("reasons", [])
        results[name] = {
            "status": result.get("status"),
            "effective_status": result.get("_effective_status"),
            "decision": result.get("decision"),
            "reasons": result.get("reasons", []),
            "expected_status": expected_status,
            "expected_reason": expected_reason,
            "matched": matched,
        }
        if not matched:
            all_matched = False
    # 缺陷用例预期全部被拦/hold/rollback：status="fail"、退出 1（先红）。
    # 改副本后单类重跑 `python main.py rollout --fixture out/defects/<文件>` 应转绿；没拦住则退 2。
    payload = {
        "status": "fail" if all_matched else "error",
        "all_blocked_as_expected": all_matched,
        "cases": results,
        "example_notice": EXAMPLE_NOTICE,
    }
    _write_json(Path(out_dir or OUT / "defects") / "summary.json", payload)
    _print_json(payload)
    return 1 if all_matched else 2


def cmd_rollout(fixture_path: str, stage_override: str | None, out_dir: Path | None = None) -> int:
    import rollout

    source = Path(fixture_path)
    try:
        manifest = json.loads(source.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError) as exc:
        _print_json({"status": "error", "error": str(exc), "example_notice": EXAMPLE_NOTICE})
        return 2

    if stage_override:
        override_stage = rollout.stage_by_name(stage_override)
        if override_stage is None:
            _print_json(
                {
                    "status": "error",
                    "error": f"unknown stage: {stage_override}",
                    "reasons": ["unknown_stage"],
                    "example_notice": EXAMPLE_NOTICE,
                }
            )
            return 2
        manifest["stage"] = stage_override

    target_dir = Path(out_dir) if out_dir else OUT / "rollout"
    temp_path = target_dir / f"_manifest_{source.name}"
    _write_json(temp_path, manifest)
    result = evaluate_rollout_fixture(temp_path)
    temp_path.unlink(missing_ok=True)

    payload = {key: value for key, value in result.items() if not key.startswith("_")}
    if result.get("_effective_status"):
        payload["effective_status"] = result["_effective_status"]

    out_file = target_dir / f"{source.stem}.json"
    _write_json(out_file, payload)
    payload["out_file"] = str(out_file)
    _print_json(payload)
    if result.get("status") == "error":
        return 2
    return 0 if result.get("decision") == "expand" else 1


def cmd_cases() -> int:
    import feedback
    import tracking

    results: dict[str, Any] = {}
    all_matched = True

    event_payload = json.loads((FIXTURES / "event_cases.json").read_text(encoding="utf-8"))
    event_rows: list[dict[str, Any]] = []
    for case in event_payload["cases"]:
        actual = tracking.validate_event(case["event"])
        destination = "accepted" if not actual else "quarantined"
        matched = actual == case["expected"]
        event_rows.append(
            {
                "name": case["name"],
                "expected": case["expected"],
                "actual": actual,
                "destination": destination,
                "matched": matched,
            }
        )
        if not matched:
            all_matched = False
    results["event_cases"] = event_rows

    dedup_rows: list[dict[str, Any]] = []
    for case in event_payload.get("dedup_cases", []):
        processed = tracking.process_events(case["events"])
        actual = {
            "accepted": processed["counts"]["accepted"],
            "dropped": processed["counts"]["dropped"],
            "dropped_reasons": [r for item in processed["dropped"] for r in item["reasons"]],
        }
        matched = actual == case["expected"]
        dedup_rows.append({"name": case["name"], "expected": case["expected"], "actual": actual, "matched": matched})
        if not matched:
            all_matched = False
    results["dedup_cases"] = dedup_rows

    feedback_payload = json.loads((FIXTURES / "feedback_cases.json").read_text(encoding="utf-8"))
    feedback_rows: list[dict[str, Any]] = []
    for case in feedback_payload["cases"]:
        actual = feedback.validate_feedback(case["record"])
        matched = actual == case["expected_reasons"]
        feedback_rows.append(
            {
                "name": case["name"],
                "expected": case["expected_reasons"],
                "actual": actual,
                "matched": matched,
            }
        )
        if not matched:
            all_matched = False
    results["feedback_cases"] = feedback_rows

    transition_rows: list[dict[str, Any]] = []
    for case in feedback_payload["transitions"]:
        actual = feedback.is_valid_transition(case["old"], case["new"])
        matched = actual == case["expected"]
        transition_rows.append(
            {
                "name": f"{case['old']}->{case['new']}",
                "expected": case["expected"],
                "actual": actual,
                "matched": matched,
            }
        )
        if not matched:
            all_matched = False
    results["transitions"] = transition_rows

    payload = {
        "status": "ok" if all_matched else "fail",
        "event_cases": event_rows,
        "dedup_cases": dedup_rows,
        "feedback_cases": feedback_rows,
        "transitions": transition_rows,
        "example_notice": EXAMPLE_NOTICE,
    }
    _print_json(payload)
    return 0 if all_matched else 1


def cmd_check() -> int:
    import feedback
    import metrics
    import rollout
    import tracking

    checks: list[tuple[str, bool, str]] = []

    def add(name: str, ok: bool, detail: str) -> None:
        checks.append((name, ok, detail))

    add(
        "contract_events",
        tracking.contract_events() == ["draft_created", "draft_decided", "feedback_submitted", "item_published"],
        "4 teaching events",
    )
    good_event = {
        "event_id": "XE9001",
        "event_name": "draft_created",
        "event_time": 1800000600,
        "processing_time": 1800000610,
        "schema_version": "1.0",
        "seller_id": "XS0001",
        "draft_id": "XD0001",
    }
    add("validate_valid", tracking.validate_event(good_event) == [], "valid event passes")
    add(
        "validate_pii",
        "forbidden_pii_field" in tracking.validate_event({**good_event, "seller_phone": "x"}),
        "pii rejected",
    )
    dup = tracking.process_events([good_event, good_event])
    add("dedup", dup["counts"]["dropped"] == 1 and dup["counts"]["accepted"] == 1, "same event_id counted once")
    empty_funnel = metrics.funnel_metrics([])
    add(
        "funnel_none",
        empty_funnel["steps"][1]["rate_from_first"] is None and empty_funnel["conclusion_allowed"] is False,
        "no data -> None, not 0",
    )
    add("slice_floor", metrics.slice_status(5, 10) == "insufficient_slice", "small slice observation only")
    add(
        "feedback_flow",
        feedback.is_valid_transition("new", "triaged") and not feedback.is_valid_transition("new", "closed"),
        "no skipping states",
    )
    add(
        "rollout_order",
        rollout.rollout_decision(False, {}, None, True) == ("hold", ["data_quality_issue"]),
        "quality first",
    )
    add(
        "rollout_guardrail",
        rollout.rollout_decision(
            True,
            {"error_rate": 0.5, "negative_feedback_rate": 0.0, "p95_ms": 1, "cost_per_1000": 1, "reject_rate": 0.0},
            None,
            False,
        )
        == ("rollback", ["guardrail_breached:error_rate"]),
        "guardrail before primary",
    )
    add(
        "bucket_deterministic",
        rollout.bucket_of("a18-v0.2", "XS0001") == rollout.bucket_of("a18-v0.2", "XS0001"),
        "same input same bucket",
    )
    if (DATA / "summary.json").exists():
        summary = json.loads((DATA / "summary.json").read_text(encoding="utf-8"))
        add("data_summary", summary.get("event_count") == 94 and summary.get("feedback_count") == 12, "fixture counts")
    else:
        add("data_summary", False, "run `python main.py data` first")

    passed = sum(1 for _, ok, _ in checks if ok)
    for name, ok, detail in checks:
        print(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}")
    print(f"check 汇总：{passed}/{len(checks)} 通过")
    print(
        "A18 check：离线文本/结构 + 小段行为检查（事件契约校验、去重、口径切片、反馈闭环、放量决策、曝光分桶）；"
        "不是模型评测、增长评估、安全审计或合规结论。"
    )
    return 0 if passed == len(checks) else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="A18 增长：埋点、反馈闭环、灰度离线演练（测试夹具，不是数据集）")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("data", help="生成事件/反馈/曝光合成测试夹具与 summary.json")
    sub.add_parser("cases", help="逐条跑 event_cases.json 与 feedback_cases.json 夹具")
    p_run = sub.add_parser("run", help="离线端到端演练（默认写入 out/run/）")
    p_run.add_argument("--out", default=None)
    p_def = sub.add_parser("defects", help="复制缺陷夹具到 out/defects/ 并验证阻断/暂停/回滚")
    p_def.add_argument("--out", default=None)
    p_roll = sub.add_parser("rollout", help="分阶段灰度与护栏决策演练（只读夹具字段）")
    p_roll.add_argument("--fixture", default=str(FIXTURES / "rollout_ok.json"))
    p_roll.add_argument("--stage", default=None)
    p_roll.add_argument("--out", default=None)
    sub.add_parser("check", help="离线文本/结构 + 小段行为检查")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "data":
        return cmd_data()
    if args.command == "cases":
        return cmd_cases()
    if args.command == "run":
        return cmd_run(args.out)
    if args.command == "defects":
        return cmd_defects(args.out)
    if args.command == "rollout":
        return cmd_rollout(args.fixture, args.stage, args.out)
    if args.command == "check":
        return cmd_check()
    return 2


if __name__ == "__main__":
    sys.exit(main())
