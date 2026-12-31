"""A17 软件测试：教学集生成、对象存储与预签名、助手流程、权限审批、审计链、发布门与 CLI。

所有数据为合成教学集与测试夹具，不是平台真实数据；不联网、不调用真实对象存储/
OCR/VLM/LLM/审核/监控/特性开关，不使用 GPU。这些是软件测试与离线校验，不是模型评测、
安全审计或合规结论。
"""

from __future__ import annotations

import json
import struct
import sys
from pathlib import Path

import pytest

BASE = Path(__file__).resolve().parents[1]
if str(BASE) not in sys.path:
    sys.path.insert(0, str(BASE))

import assistant  # noqa: E402
import data  # noqa: E402
import main as cli  # noqa: E402
import object_store  # noqa: E402
import permissions  # noqa: E402
import release_gate  # noqa: E402

FIXTURES = BASE / "fixtures"


def _jpeg_with_metadata() -> bytes:
    # SOI + APP1 + APP2 + COM + 最小 SOS + 熵数据 + EOI
    def seg(marker: int, payload: bytes) -> bytes:
        return bytes([0xFF, marker]) + struct.pack(">H", len(payload) + 2) + payload

    return (
        b"\xff\xd8"
        + seg(0xE1, b"Exif\x00\x00hidden-coords")
        + seg(0xE2, b"ICC_PROFILE\x00fake")
        + seg(0xFE, b"comment")
        + seg(0xDA, b"\x00\x01\x00\x00")
        + b"\x12\x34\x56"
        + b"\xff\xd9"
    )


def test_generate_teaching_set(tmp_path: Path):
    summary = data.generate(tmp_path)
    drafts = [json.loads(line) for line in (tmp_path / "drafts.jsonl").read_text(encoding="utf-8").splitlines()]
    assert len(drafts) == 60
    assert [d["draft_id"] for d in drafts[:2]] == ["DA0001", "DA0002"]
    assert drafts[-1]["draft_id"] == "DA0060"
    assert drafts[0]["image_id"] == "PA0001"
    assert all(tuple(sorted(d.keys())) == tuple(sorted(data.FIELDS)) for d in drafts)
    assert summary["draft_split"] == {"train": 36, "dev": 12, "test": 12}
    assert summary["gen_seed"] == 3021 and summary["split_seed"] == 3022
    assert summary["license"] == "教学示例" and summary["source"] == "synthetic"
    assert set(summary["risk_flag_enum"]) == set(data.RISK_FLAG_ENUM)
    for d in drafts:
        assert d["human_decision"] in ("accept", "edit", "reject")
        assert isinstance(d["price_suggestion"], int) and d["price_suggestion"] > 0
        for flag in d["risk_flags"]:
            assert flag in data.RISK_FLAG_ENUM
        png = (tmp_path / "images" / f"{d['image_id']}.png").read_bytes()
        assert png.startswith(b"\x89PNG\r\n\x1a\n")
    assert summary["risk_flags"] == {flag: summary["risk_flags"][flag] for flag in data.RISK_FLAG_ENUM}
    assert sum(summary["risk_flags"].values()) >= 1
    assert sum(summary["human_decision"].values()) == 60


def test_repo_data_matches_generator(tmp_path: Path):
    """若仓库已有 `data/`（已跑过 `python main.py data`），其内容应与生成器输出一致。"""
    generated = tmp_path / "gen"
    data.generate(generated)
    if not data.DRAFTS_PATH.exists():
        pytest.skip("data/ 尚未生成：先跑 `python main.py data`")
    assert data.DRAFTS_PATH.read_text(encoding="utf-8") == (generated / "drafts.jsonl").read_text(encoding="utf-8")
    assert data.SUMMARY_PATH.read_text(encoding="utf-8") == (generated / "summary.json").read_text(encoding="utf-8")
    assert len(list(data.IMAGES_DIR.glob("PA*.png"))) == 60


def test_generate_is_deterministic(tmp_path: Path):
    a, b = tmp_path / "a", tmp_path / "b"
    data.generate(a)
    data.generate(b)
    assert (a / "drafts.jsonl").read_text(encoding="utf-8") == (b / "drafts.jsonl").read_text(encoding="utf-8")
    assert (a / "images" / "PA0001.png").read_bytes() == (b / "images" / "PA0001.png").read_bytes()


def test_png_scrub_removes_text_chunk():
    png = data.make_png(8, 8, (200, 60, 60), "synthetic comment")
    assert b"tEXt" in png
    scrubbed = object_store.scrub_png(png)
    assert b"tEXt" not in scrubbed
    assert not object_store.has_residual_metadata(scrubbed, "image/png")
    assert object_store.detect_magic(scrubbed) == "image/png"


def test_jpeg_scrub_removes_app_and_comment():
    raw = _jpeg_with_metadata()
    assert object_store.detect_magic(raw) == "image/jpeg"
    scrubbed = object_store.scrub_jpeg(raw)
    assert b"hidden-coords" not in scrubbed
    assert b"ICC_PROFILE" not in scrubbed
    assert b"comment" not in scrubbed
    assert scrubbed.endswith(b"\xff\xd9")


def test_upload_cases_match_violations():
    payload = json.loads((FIXTURES / "upload_cases.json").read_text(encoding="utf-8"))
    for case in payload["cases"]:
        assert object_store.upload_violations(case["meta"], payload["policy"]) == case["expected"], case["name"]


def test_accept_upload_cleans_and_checks():
    png = data.make_png(8, 8, (60, 90, 200), "synthetic comment")
    upload = {"content_type": "image/png", "filename": "PA0001.png", "scan_status": "clean"}
    result = object_store.accept_upload(png, upload)
    assert result["status"] == "ok"
    assert result["violations"] == []
    assert result["metadata_removed"] is True
    assert result["scrubbed_bytes"] < result["size_bytes"]
    assert result["detected_type"] == "image/png"


def test_presign_valid_expired_bad_signature_scope():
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
    assert object_store.verify_presigned(token, upload, now=500.0, secret="test-secret") == []
    assert object_store.verify_presigned(token, upload, now=1001.0, secret="test-secret") == ["expired"]
    assert object_store.verify_presigned(token, {**upload, "key": "PA0002.png"}, now=500.0, secret="test-secret") == [
        "scope_mismatch"
    ]
    assert object_store.verify_presigned(token, upload, now=500.0, secret="wrong-secret") == ["bad_signature"]


def test_presign_failure_order():
    token = object_store.presign("b", "k", "image/png", 10, "s", 10.0, secret="sec")
    tampered = {**token, "signature": "0" * 64}
    upload = {"bucket": "b", "key": "other", "content_type": "image/png", "max_bytes": 10, "seller_id": "s"}
    assert object_store.verify_presigned(tampered, upload, now=11.0, secret="sec") == [
        "bad_signature",
        "expired",
        "scope_mismatch",
    ]


def test_local_bucket_roundtrip(tmp_path: Path):
    bucket = object_store.LocalBucket(tmp_path, "bucket-a17")
    bucket.put("seller/PA0001.png", b"abc", {"scan_status": "clean"})
    assert bucket.exists("seller/PA0001.png")
    assert bucket.get("seller/PA0001.png") == b"abc"
    assert bucket.list_keys() == ["seller/PA0001.png"]


def test_assistant_flow_states_and_feedback():
    draft_no_flag = {
        "draft_id": "DA0001",
        "item_id": "SP001",
        "image_id": "PA0001",
        "title_draft": "t",
        "desc_draft": "d",
        "price_suggestion": 100,
        "risk_flags": [],
        "human_decision": "accept",
    }
    draft_flag = {**draft_no_flag, "draft_id": "DA0002", "risk_flags": ["price_outlier"]}
    assert assistant.draft_issues(draft_no_flag) == []
    assert assistant.initial_status(draft_no_flag) == "draft_ready"
    assert assistant.initial_status(draft_no_flag, scan_status="pending") == "uploaded"
    assert assistant.route_bucket(draft_no_flag) == "ready_to_publish"
    assert assistant.route_bucket(draft_flag) == "pending_review"
    result = assistant.seller_action(draft_no_flag, "accept")
    assert result["status"] == "ready_to_publish" and result["event"]["decision"] == "accept"
    rejected = assistant.seller_action(draft_flag, "reject")
    assert rejected["status"] == "rejected"
    edited = assistant.seller_action(draft_no_flag, "edit", {"title_draft": "新标题"})
    assert edited["draft"]["title_draft"] == "新标题" and edited["event"]["edited"] is True
    assert edited["event"]["version"] == "msg-1"
    assert len(edited["versions"]) == 1
    assert edited["versions"][0]["base_version"] == "seller-v1"
    second_edit = assistant.seller_action(edited["draft"], "edit", {"desc_draft": "改后描述"})
    assert second_edit["event"]["version"] == "msg-2"
    assert [v["version"] for v in second_edit["versions"]] == ["msg-1", "msg-2"]
    assert assistant.seller_action(draft_no_flag, "accept")["event"]["version"] == "seller-v1"
    assert assistant.seller_action(draft_no_flag, "skip")["status"] == "error"
    assert assistant.travel_status("draft_ready", "ready_to_publish") is True
    assert assistant.travel_status("uploaded", "published") is False


def test_feedback_metrics_calculation():
    payload = json.loads((FIXTURES / "feedback_events.json").read_text(encoding="utf-8"))
    metrics = assistant.feedback_metrics(payload["events"], payload["failures"], payload["latency_ms"])
    assert metrics["total_decisions"] == 10
    assert metrics["accept"] == 5 and metrics["edit"] == 3 and metrics["reject"] == 2
    assert metrics["accept_rate"] == 0.5
    assert metrics["risk_escalation_count"] == 3
    assert metrics["risk_escalation_rate"] == 0.3
    assert metrics["failure_rate"] == round(1 / 11, 4)
    assert metrics["p95_ms"] == 2300
    empty = assistant.feedback_metrics([])
    assert empty["accept_rate"] is None and empty["p95_ms"] is None


def test_permissions_roles_and_ownership():
    seller = {"id": "seller-sp001", "role": "seller"}
    assert permissions.can_perform(seller, "upload") == []
    assert permissions.can_perform(seller, "view_own_draft", owner="seller-sp002") == ["not_object_owner"]
    assert permissions.can_perform(seller, "decide_own_draft") == ["not_object_owner"]
    assert permissions.can_perform(seller, "request_publish") == ["not_object_owner"]
    assert permissions.can_perform(seller, "view_own_draft", owner="seller-sp001") == []
    assert permissions.can_perform(seller, "toggle_flag") == ["action_not_allowed_for_role"]
    assert permissions.can_perform({"id": "x", "role": "root"}, "upload") == ["unknown_role"]
    reviewer = {"id": "reviewer-01", "role": "reviewer"}
    assert permissions.can_perform(reviewer, "approve_risk") == []
    assert permissions.can_perform(reviewer, "apply_release") == ["action_not_allowed_for_role"]


def test_approval_requires_reviewer_actor_and_reviewer_role():
    risky = {"draft_id": "DA0002", "risk_flags": ["price_outlier"]}
    approval = {
        "decision": "approve",
        "reviewer": "reviewer-01",
        "reason": "人工核对通过",
        "submitted_by": "seller-sp001",
    }
    # 缺少 reviewer_role 时，真正起作用的应是 actor["role"]
    assert permissions.approval_decision(risky, {"id": "reviewer-01", "role": "reviewer"}, approval) == (
        "allowed",
        [],
    )
    assert permissions.approval_decision(risky, {"id": "operator-01", "role": "operator"}, approval) == (
        "denied",
        ["approver_not_reviewer"],
    )
    assert permissions.approval_decision(
        risky, {"id": "reviewer-01", "role": "reviewer"}, {**approval, "reviewer_role": "operator"}
    ) == ("denied", ["approver_not_reviewer"])
    assert permissions.approval_decision(
        risky, {"id": "reviewer-01", "role": "reviewer"}, {**approval, "decision": "reject"}
    ) == ("denied", ["approval_not_approved"])
    assert permissions.approval_decision(
        risky, {"id": "reviewer-01", "role": "reviewer"}, {**approval, "reviewer": ""}
    ) == ("denied", ["missing_reviewer"])
    assert permissions.approval_decision(risky, {"id": "", "role": "reviewer"}, approval) == (
        "denied",
        ["missing_actor"],
    )
    assert permissions.approval_decision(
        risky,
        {"id": "reviewer-01", "role": "reviewer"},
        {**approval, "reviewer": "seller-sp001", "submitted_by": "seller-sp001"},
    ) == ("denied", ["separation_of_duties_violation"])


def test_approval_cases_match_decisions():
    payload = json.loads((FIXTURES / "approval_cases.json").read_text(encoding="utf-8"))
    for case in payload["cases"]:
        decision, reasons = permissions.approval_decision(case["draft"], case["actor"], case["approval"])
        assert decision == case["expected"], case["name"]
        assert reasons == case["expected_reasons"], case["name"]


def test_audit_chain_detects_tamper_delete_reorder(tmp_path: Path):
    path = tmp_path / "audit.jsonl"
    log = permissions.AuditLog(path)
    seller = {"id": "seller-sp001", "role": "seller"}
    operator = {"id": "operator-01", "role": "operator"}
    log.append(seller, "upload", "DA0001", request_id="req-1", trace_id="trace-1")
    log.append(operator, "apply_release", "release_pointer", before="v0.1", after="v0.2", reason="init")
    log.append(operator, "toggle_flag", "flag-a17-v0.2", before=False, after=True, reason="gray 10%")
    assert log.verify() == (True, None)
    assert len(log.records) == 3
    assert log.records[0]["prev_hash"] == permissions.GENESIS_HASH

    tampered = [dict(r) for r in log.records]
    tampered[1]["reason"] = "改写"
    assert permissions.verify_audit_chain(tampered) == (False, 2)

    extra_field = [dict(r) for r in log.records]
    extra_field[0]["injected"] = "x"
    assert permissions.verify_audit_chain(extra_field) == (False, 1)

    deleted = [log.records[0], log.records[2]]
    assert permissions.verify_audit_chain(deleted) == (False, 2)

    reordered = [log.records[0], log.records[2], log.records[1]]
    assert permissions.verify_audit_chain(reordered) == (False, 2)

    assert permissions.verify_audit_chain([]) == (True, None)


def test_audit_log_append_only_on_disk(tmp_path: Path):
    path = tmp_path / "audit.jsonl"
    log = permissions.AuditLog(path)
    log.append({"id": "operator-01", "role": "operator"}, "toggle_flag", "flag", before=False, after=True)
    lines = path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    reloaded = permissions.AuditLog(path)
    assert reloaded.verify() == (True, None)


def test_release_ok_and_bad_manifests():
    ok = release_gate.load_manifest(FIXTURES / "release_ok.json")
    assert release_gate.release_blockers(ok) == []
    cases = {
        "release_bad_regression.json": "regression_gate_not_pass",
        "release_bad_compliance.json": "compliance_not_ready",
        "release_bad_missing_pointer.json": "missing_version_pointers",
        "release_bad_no_approval.json": "missing_approval",
        "release_bad_no_rollback.json": "missing_rollback_plan",
        "release_bad_same_approver.json": "same_approver",
    }
    for name, expected in cases.items():
        manifest = release_gate.load_manifest(FIXTURES / name)
        blockers = release_gate.release_blockers(manifest)
        assert expected in blockers, name
        assert blockers == release_gate.blocked_reason(blockers)


def test_release_blockers_full_order():
    manifest = {
        "version_pointers": {},
        "expected_pointers": {"eval_set_version": "eval-v1"},
        "regression_gate_status": "skip",
        "compliance_recommendation": "pending_confirmation",
        "approval": {"release_owner": "a", "reviewer": "a"},
        "rollback_plan": {},
    }
    assert release_gate.release_blockers(manifest) == [
        "missing_version_pointers",
        "version_pointer_mismatch",
        "regression_gate_not_pass",
        "compliance_not_ready",
        "same_approver",
        "missing_rollback_plan",
    ]


def test_release_previous_version_is_required_pointer():
    ok = release_gate.load_manifest(FIXTURES / "release_ok.json")
    without_prev = {
        **ok,
        "version_pointers": {k: v for k, v in ok["version_pointers"].items() if k != "previous_version"},
    }
    assert "missing_version_pointers" in release_gate.release_blockers(without_prev)
    # rollback_plan 里的 previous_version 仍在，不能抵消 pointers 里的缺失
    assert ok["rollback_plan"]["previous_version"] == "a17-v0.1"


def test_release_pointer_mismatch_and_unknown_statuses():
    manifest = release_gate.load_manifest(FIXTURES / "release_ok.json")
    shifted = {**manifest, "expected_pointers": {**manifest["expected_pointers"], "eval_set_version": "eval-v2"}}
    assert "version_pointer_mismatch" in release_gate.release_blockers(shifted)
    for bad in ("fail", "skip", "pending_confirmation", "blocked", "error", "", None, "weird"):
        blocked = {**manifest, "regression_gate_status": bad}
        assert "regression_gate_not_pass" in release_gate.release_blockers(blocked), bad
        blocked = {**manifest, "compliance_recommendation": bad}
        assert "compliance_not_ready" in release_gate.release_blockers(blocked), bad


def test_gray_bucketing_deterministic():
    first = release_gate.bucket_of("a17-v0.2", "seller-sp001")
    assert first == release_gate.bucket_of("a17-v0.2", "seller-sp001")
    assert 0 <= first < 100
    assert release_gate.in_gray("a17-v0.2", "seller-sp001", 100) is True
    assert release_gate.in_gray("a17-v0.2", "seller-sp001", 0) is False
    summary = release_gate.gray_summary("a17-v0.2", ["seller-sp001", "seller-sp002", "seller-sp003"], 100)
    assert summary["in_gray"] == 3 and summary["total"] == 3


def test_guardrails_and_rollback():
    payload = json.loads((FIXTURES / "gray_observations.json").read_text(encoding="utf-8"))
    assert release_gate.guardrail_breaches(payload["observed"], payload["thresholds"]) == []
    breached = {**payload["observed"], "error_rate": 0.5, "p95_ms": 9999}
    assert release_gate.guardrail_breaches(breached, payload["thresholds"]) == ["error_rate", "p95_ms"]
    manifest = release_gate.load_manifest(FIXTURES / "release_ok.json")
    result = release_gate.rollback_state(manifest)
    assert result["status"] == "ok"
    assert result["active_before"] == "a17-v0.2" and result["active_after"] == "a17-v0.1"
    assert result["event"]["action"] == "rollback"


def test_cli_run_and_defects(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    data.generate(tmp_path / "data")
    # 用临时教学集：把 assistant 读取路径指向 tmp 数据目录
    import assistant as assistant_module

    original_drafts = assistant_module.DRAFTS_PATH
    try:
        assistant_module.DRAFTS_PATH = tmp_path / "data" / "drafts.jsonl"
        assert cli.main(["run", "--out", str(tmp_path / "run")]) == 0
        summary = json.loads((tmp_path / "run" / "summary.json").read_text(encoding="utf-8"))
        assert summary["status"] == "ok"
        assert summary["audit_chain_ok"] is True
        assert summary["release_gate"]["status"] == "ok"
    finally:
        assistant_module.DRAFTS_PATH = original_drafts
    assert cli.main(["defects", "--out", str(tmp_path / "defects")]) == 1
    defect_summary = json.loads((tmp_path / "defects" / "summary.json").read_text(encoding="utf-8"))
    assert defect_summary["status"] == "fail"
    assert defect_summary["all_blocked_as_expected"] is True
    # 副本改动后单类重跑：把回归门改回 pass 应放行（先红后绿）
    copy_path = tmp_path / "defects" / "release_bad_regression.json"
    copy_payload = json.loads(copy_path.read_text(encoding="utf-8"))
    copy_payload["regression_gate_status"] = "pass"
    copy_path.write_text(json.dumps(copy_payload, ensure_ascii=False), encoding="utf-8")
    assert cli.main(["release", "--manifest", str(copy_path)]) == 0
    capsys.readouterr()


def test_cli_release_missing_input_exit_2(tmp_path: Path):
    assert cli.main(["release", "--manifest", str(tmp_path / "nope.json")]) == 2


def test_cli_run_without_data_is_error_exit_2(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    import assistant as assistant_module

    monkeypatch.setattr(assistant_module, "DRAFTS_PATH", tmp_path / "missing.jsonl")
    assert cli.main(["run", "--out", str(tmp_path / "run")]) == 2


def test_exit_code_mapping():
    assert cli.exit_code_for("ok") == 0
    assert cli.exit_code_for("fail") == 1
    assert cli.exit_code_for("ok_with_skip") == 1
    assert cli.exit_code_for("skip") == 1
    assert cli.exit_code_for("weird") == 2


def test_cli_cases_runs_fixtures(capsys: pytest.CaptureFixture[str]):
    assert cli.main(["cases"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["status"] == "ok"
    assert len(out["upload_cases"]) == 10
    assert len(out["approval_cases"]) == 6
    assert all(row["matched"] for row in out["upload_cases"])
    assert all(row["matched"] for row in out["approval_cases"])


def test_cli_rollback_writes_audit_event(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
):
    monkeypatch.setattr(cli, "OUT", tmp_path)
    assert cli.main(["release", "--rollback"]) == 0
    payload = json.loads(capsys.readouterr().out)
    rollback = payload["rollback"]
    assert rollback["status"] == "ok"
    assert rollback["audit_appended"] is True
    assert rollback["audit_chain_ok"] is True
    active = json.loads((tmp_path / "release" / "active_version.json").read_text(encoding="utf-8"))
    assert active["active_version"] == "a17-v0.1" and active["event"]["action"] == "rollback"
    audit_lines = (tmp_path / "release" / "audit.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(audit_lines) == 1
    record = json.loads(audit_lines[0])
    assert record["action"] == "rollback" and record["before"] == "a17-v0.2" and record["after"] == "a17-v0.1"
    assert record["reason"] == "guardrail_breached"


def test_cli_rollback_fails_on_tampered_audit_chain(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
):
    monkeypatch.setattr(cli, "OUT", tmp_path)
    assert cli.main(["release", "--rollback"]) == 0
    capsys.readouterr()
    audit_path = tmp_path / "release" / "audit.jsonl"
    record = json.loads(audit_path.read_text(encoding="utf-8").splitlines()[0])
    record["reason"] = "被篡改"
    audit_path.write_text(json.dumps(record, ensure_ascii=False) + "\n", encoding="utf-8")
    assert cli.main(["release", "--rollback"]) == 1
    payload = json.loads(capsys.readouterr().out)
    assert payload["status"] == "fail"
    assert payload["rollback"]["audit_chain_ok"] is False
    assert payload["rollback"]["audit_first_bad_seq"] == 1


def test_scrub_webp_removes_metadata_chunks():
    def chunk(fourcc: bytes, payload: bytes) -> bytes:
        pad = b"\x00" if len(payload) % 2 else b""
        return fourcc + struct.pack("<I", len(payload)) + payload + pad

    webp = (
        b"RIFF"
        + struct.pack("<I", 0)
        + b"WEBP"
        + chunk(b"VP8X", b"\x00" * 10)
        + chunk(b"EXIF", b"hidden-coords")
        + chunk(b"XMP ", b"xmp-data")
        + chunk(b"ICCP", b"profile")
        + chunk(b"VP8 ", b"\x01\x02\x03\x04")
    )
    assert object_store.detect_magic(webp) == "image/webp"
    assert object_store.has_residual_metadata(webp, "image/webp") is True
    scrubbed = object_store.scrub_webp(webp)
    assert b"hidden-coords" not in scrubbed and b"xmp-data" not in scrubbed and b"profile" not in scrubbed
    assert not object_store.has_residual_metadata(scrubbed, "image/webp")
    assert struct.unpack("<I", scrubbed[4:8])[0] == len(scrubbed) - 8
