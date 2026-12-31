"""A17 发布助手离线演练 CLI：data / cases / run / defects / release / check。

所有输入来自本目录 `fixtures/` 或 `data/` 的测试夹具与合成教学集，不联网、
不调用真实对象存储/OCR/VLM/LLM/审核/监控/特性开关，不 import A12–A16 目录。
状态与退出码：`ok` 退 0；`fail`/`ok_with_skip`/`skip`/阻断退 1；参数/输入/契约错误退 2。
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
OUT = BASE / "out"

EXAMPLE_NOTICE = (
    "测试夹具/教学构造，不是数据集；阈值、配额、保留期与灰度比例是示例参数，"
    "不是平台规则或发布决定；不输出合规通过/允许上线"
)

DEFECT_COPIES = {
    "release_bad_regression.json": "regression_gate_not_pass",
    "release_bad_compliance.json": "compliance_not_ready",
    "release_bad_missing_pointer.json": "missing_version_pointers",
    "release_bad_no_approval.json": "missing_approval",
    "release_bad_no_rollback.json": "missing_rollback_plan",
    "release_bad_same_approver.json": "same_approver",
}

EXIT_CODES = {"ok": 0, "fail": 1, "skip": 1, "ok_with_skip": 1, "error": 2}


def exit_code_for(status: str) -> int:
    return EXIT_CODES.get(status, 2)


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _print_json(payload: dict[str, Any]) -> None:
    print(json.dumps(payload, ensure_ascii=False, indent=2))


def cmd_data() -> int:
    import data

    summary = data.generate()
    _print_json(summary)
    return 0


def cmd_run(out_dir: Path | None = None) -> int:
    import assistant
    import permissions
    import release_gate

    target = Path(out_dir) if out_dir else OUT / "run"
    try:
        drafts = assistant.load_drafts()
    except FileNotFoundError as exc:
        _print_json({"status": "error", "error": str(exc), "note": EXAMPLE_NOTICE})
        return 2
    run_summary = assistant.run_assistant()

    audit_path = target / "audit.jsonl"
    if audit_path.exists():
        audit_path.unlink()
    log = permissions.AuditLog(audit_path)
    seller = {"id": assistant.owner_of(drafts[0]), "role": "seller"}
    operator = {"id": "operator-01", "role": "operator"}
    log.append(
        seller,
        "upload",
        drafts[0]["draft_id"],
        after={"status": "pending_review"},
        request_id="req-a17-001",
        trace_id="trace-a17-001",
    )
    log.append(
        operator,
        "apply_release",
        "release_pointer",
        before="a17-v0.1",
        after="a17-v0.2",
        reason="gray rollout initialized",
        request_id="req-a17-002",
        trace_id="trace-a17-002",
    )
    chain_ok, bad_seq = log.verify()

    manifest = release_gate.load_manifest(FIXTURES / "release_ok.json")
    observations = json.loads((FIXTURES / "gray_observations.json").read_text(encoding="utf-8"))
    gate = release_gate.evaluate_release(manifest, observations)

    status = "ok" if run_summary["feedback"]["failure_count"] == 0 and chain_ok and gate["status"] == "ok" else "fail"
    summary = {
        "status": status,
        "assistant": run_summary,
        "audit_chain_ok": chain_ok,
        "audit_first_bad_seq": bad_seq,
        "audit_records": len(log.records),
        "release_gate": gate,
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
    import release_gate

    copied = prepare_defects(out_dir)
    results: dict[str, Any] = {}
    all_matched = True
    for name, expected in DEFECT_COPIES.items():
        manifest = release_gate.load_manifest(copied[name])
        gate = release_gate.evaluate_release(manifest)
        matched = expected in gate["blockers"]
        results[name] = {
            "status": gate["status"],
            "blockers": gate["blockers"],
            "expected_blocker": expected,
            "matched": matched,
        }
        if gate["status"] != "fail" or not matched:
            all_matched = False
    # 缺陷用例预期全部被阻断：status="fail"、退出 1（先红）。
    # 改副本后单类重跑 `python main.py release --manifest out/defects/<文件>` 应转绿；若没拦住则退 2。
    payload = {
        "status": "fail" if all_matched else "error",
        "all_blocked_as_expected": all_matched,
        "cases": results,
        "example_notice": EXAMPLE_NOTICE,
    }
    _write_json(Path(out_dir or OUT / "defects") / "summary.json", payload)
    _print_json(payload)
    return 1 if all_matched else 2


def cmd_release(manifest_path: str, rollback: bool, observations_path: str | None) -> int:
    import release_gate

    try:
        manifest = release_gate.load_manifest(manifest_path)
    except (FileNotFoundError, ValueError, json.JSONDecodeError) as exc:
        _print_json({"status": "error", "error": str(exc), "note": EXAMPLE_NOTICE})
        return 2
    observations = None
    if observations_path:
        try:
            observations = json.loads(Path(observations_path).read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError) as exc:
            _print_json({"status": "error", "error": str(exc), "note": EXAMPLE_NOTICE})
            return 2
    gate = release_gate.evaluate_release(manifest, observations)
    payload: dict[str, Any] = {"status": gate["status"], "release_gate": gate, "example_notice": EXAMPLE_NOTICE}
    if rollback:
        import permissions

        target_dir = OUT / "release"
        result = release_gate.rollback_state(manifest)
        payload["rollback"] = result
        if result["status"] != "ok":
            payload["status"] = "fail"
        else:
            audit_path = target_dir / "audit.jsonl"
            log = permissions.AuditLog(audit_path)
            operator = {"id": "operator-01", "role": "operator"}
            event = result["event"]
            log.append(
                operator,
                event["action"],
                event["object"],
                before=event["before"],
                after=event["after"],
                reason=event["reason"],
                request_id="req-a17-rollback",
                trace_id="trace-a17-rollback",
            )
            chain_ok, bad_seq = log.verify()
            _write_json(
                target_dir / "active_version.json",
                {
                    "active_version": result["active_after"],
                    "previous_active": result["active_before"],
                    "reason": result["reason"],
                    "event": event,
                },
            )
            payload["rollback"]["audit_appended"] = True
            payload["rollback"]["audit_path"] = str(audit_path)
            payload["rollback"]["audit_chain_ok"] = chain_ok
            payload["rollback"]["audit_first_bad_seq"] = bad_seq
            if not chain_ok:
                payload["status"] = "fail"
    _print_json(payload)
    return exit_code_for(payload["status"])


def cmd_cases() -> int:
    """逐条跑上传夹具与审批夹具，打印 expected 与实际结果；全部一致退出 0，否则退出 1。"""
    import object_store
    import permissions

    results: dict[str, Any] = {}
    all_matched = True

    upload_payload = json.loads((FIXTURES / "upload_cases.json").read_text(encoding="utf-8"))
    upload_rows: list[dict[str, Any]] = []
    for case in upload_payload["cases"]:
        actual = object_store.upload_violations(case["meta"], upload_payload["policy"])
        matched = actual == case["expected"]
        upload_rows.append({"name": case["name"], "expected": case["expected"], "actual": actual, "matched": matched})
        if not matched:
            all_matched = False
    results["upload_cases"] = upload_rows

    approval_payload = json.loads((FIXTURES / "approval_cases.json").read_text(encoding="utf-8"))
    approval_rows: list[dict[str, Any]] = []
    for case in approval_payload["cases"]:
        decision, reasons = permissions.approval_decision(case["draft"], case["actor"], case["approval"])
        matched = decision == case["expected"] and reasons == case["expected_reasons"]
        approval_rows.append(
            {
                "name": case["name"],
                "expected": [case["expected"], case["expected_reasons"]],
                "actual": [decision, reasons],
                "matched": matched,
            }
        )
        if not matched:
            all_matched = False
    results["approval_cases"] = approval_rows

    payload = {
        "status": "ok" if all_matched else "fail",
        "upload_cases": upload_rows,
        "approval_cases": approval_rows,
        "example_notice": EXAMPLE_NOTICE,
    }
    _print_json(payload)
    return 0 if all_matched else 1


def cmd_check() -> int:
    import assistant
    import data
    import object_store
    import permissions
    import release_gate

    checks: list[tuple[str, bool, str]] = []

    def add(name: str, ok: bool, detail: str = "") -> None:
        checks.append((name, ok, detail))

    samples = data.IMAGES_DIR
    png_path = samples / "PA0001.png"
    add("data_exists", data.DRAFTS_PATH.exists() and png_path.exists(), "run `python main.py data` first")
    if png_path.exists():
        raw = png_path.read_bytes()
        scrubbed = object_store.scrub_png(raw)
        add("magic_png", object_store.detect_magic(raw) == "image/png", "PNG signature")
        add(
            "scrub_removes_text",
            scrubbed != raw and not object_store.has_residual_metadata(scrubbed, "image/png"),
            "tEXt removed",
        )
        token = object_store.presign(
            "bucket-a17", "PA0001.png", "image/png", 1024 * 1024, "seller-sp001", 1000.0, secret="test-secret"
        )
        upload = {
            "bucket": "bucket-a17",
            "key": "PA0001.png",
            "content_type": "image/png",
            "max_bytes": 1024 * 1024,
            "seller_id": "seller-sp001",
        }
        add(
            "presign_ok",
            object_store.verify_presigned(token, upload, now=500.0, secret="test-secret") == [],
            "valid token",
        )
        add(
            "presign_expired",
            "expired" in object_store.verify_presigned(token, upload, now=1001.0, secret="test-secret"),
            "expired token",
        )
    add("audit_chain_fn", permissions.verify_audit_chain([]) == (True, None), "empty chain")
    ok_manifest = release_gate.load_manifest(FIXTURES / "release_ok.json")
    bad_manifest = release_gate.load_manifest(FIXTURES / "release_bad_regression.json")
    add("release_ok", release_gate.release_blockers(ok_manifest) == [], "release_ok has no blockers")
    add(
        "release_bad", "regression_gate_not_pass" in release_gate.release_blockers(bad_manifest), "bad manifest blocked"
    )
    add(
        "gray_deterministic",
        release_gate.in_gray("a17-v0.2", "seller-sp001", 30) == release_gate.in_gray("a17-v0.2", "seller-sp001", 30),
        "same input same bucket",
    )
    if data.DRAFTS_PATH.exists():
        add("assistant_summary", assistant.run_assistant(data.DRAFTS_PATH)["draft_count"] == 60, "60 teaching drafts")
    else:
        add("assistant_summary", False, "run `python main.py data` first")

    passed = sum(1 for _, ok, _ in checks if ok)
    for name, ok, detail in checks:
        print(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}")
    print(f"check 汇总：{passed}/{len(checks)} 通过")
    print(
        "A17 check：离线文本/结构 + 小段行为检查（对象存储、审计链、发布门、灰度分桶、助手流程）；不是模型评测、安全审计或合规结论。"
    )
    return 0 if passed == len(checks) else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="A17 发布助手离线演练（测试夹具，不是数据集）")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("data", help="生成 60 条合成草案与 60 张合成 PNG")
    p_run = sub.add_parser("run", help="离线端到端演练（默认写入 out/run/）")
    p_run.add_argument("--out", default=None)
    p_def = sub.add_parser("defects", help="复制缺陷清单到 out/defects/ 并验证阻断")
    p_def.add_argument("--out", default=None)
    p_rel = sub.add_parser("release", help="发布门演练（只读清单夹具字段）")
    p_rel.add_argument("--manifest", default=str(FIXTURES / "release_ok.json"))
    p_rel.add_argument("--rollback", action="store_true")
    p_rel.add_argument("--observations", default=None)
    sub.add_parser("cases", help="逐条跑 upload_cases.json 与 approval_cases.json 夹具")
    sub.add_parser("check", help="离线文本/结构 + 小段行为检查")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "data":
        return cmd_data()
    if args.command == "run":
        return cmd_run(args.out)
    if args.command == "defects":
        return cmd_defects(args.out)
    if args.command == "release":
        return cmd_release(args.manifest, args.rollback, args.observations)
    if args.command == "cases":
        return cmd_cases()
    if args.command == "check":
        return cmd_check()
    return 2


if __name__ == "__main__":
    sys.exit(main())
