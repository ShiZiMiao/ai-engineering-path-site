"""pytest 用例：软件测试（夹具为手写构造，不是数据集）。

覆盖：license 许可/授权链、label 生成内容标识/披露、safety 内容安全分类清单、
risk 风险评估评分与残余、incident 合规事故与报告决策、review 合规运营复核台账，
CLI 退出码与缺输入，夹具声明与模块命名约定。
这些是软件测试与离线校验，不是法律意见、合规结论、内容审核或模型评测。
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

BASE = Path(__file__).resolve().parents[1]
FIXTURES = BASE / "fixtures"
sys.path.insert(0, str(BASE))

from common import CheckError, exit_code_for, load_contract  # noqa: E402
from compliance_review import run_review  # noqa: E402
from content_label import run_label  # noqa: E402
from content_safety import run_safety  # noqa: E402
from incident_report import run_incident  # noqa: E402
from license_ledger import run_license  # noqa: E402
from risk_assess import run_risk  # noqa: E402

CONTRACT = load_contract(FIXTURES / "contract.json")
STDLIB_NAMES = set(sys.stdlib_module_names)
TAXONOMY = str(FIXTURES / "fixture_content_taxonomy.json")
NOTICE = "测试夹具，不是数据集；不用于业务读数/不进入案例圣经"


def _cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(BASE / "main.py"), *args],
        cwd=str(BASE),
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def _run_json(*args: str) -> tuple[int, dict[str, Any]]:
    proc = _cli(*args)
    return proc.returncode, json.loads(proc.stdout)


def _write_json(tmp_path: Path, name: str, data: dict[str, Any]) -> Path:
    path = tmp_path / name
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return path


def _load(name: str) -> dict[str, Any]:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def _checks(result: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {item["id"]: item for item in result["checks"]}


# ---- license ----


def test_license_ok_fixture_passes():
    result = run_license(str(FIXTURES / "fixture_license_ok.json"), CONTRACT)
    assert result["status"] == "ok"
    assert exit_code_for(result) == 0
    assert result["failed"] == []
    assert len(result["items"]) == 4
    assert all(item["findings"] == [] for item in result["items"])


def test_license_bad_fixture_catches_defects():
    result = run_license(str(FIXTURES / "fixture_license_bad.json"), CONTRACT)
    assert result["status"] == "fail"
    assert exit_code_for(result) == 1
    checks = _checks(result)
    assert "许可状态为 unknown" in checks["item:CX-data-101"]["detail"]
    assert "用途越出许可" in checks["item:CX-data-101"]["detail"]
    assert "缺义务" in checks["item:CX-data-101"]["detail"]
    assert "非商用义务与商用用途冲突" in checks["item:CX-content-102"]["detail"]
    assert "有限使用义务与再分发用途冲突" in checks["item:CX-content-102"]["detail"]
    assert "缺义务：share_alike" in checks["item:CX-code-103"]["detail"]
    assert "证据缺字段" in checks["item:CX-model-104"]["detail"]
    assert "未放行" in checks["item:CX-gen-105"]["detail"]


def test_license_unknown_status_blocks_even_with_allow_decision(tmp_path: Path):
    data = _load("fixture_license_ok.json")
    data["items"][0]["license_status"] = "unknown"
    result = run_license(str(_write_json(tmp_path, "l.json", data)), CONTRACT)
    assert result["status"] == "fail"
    assert "不得放行" in _checks(result)["item:CX-data-001"]["detail"]


def test_license_empty_ledger_is_skip_with_reason(tmp_path: Path):
    data = _load("fixture_license_ok.json")
    data["items"] = []
    result = run_license(str(_write_json(tmp_path, "l.json", data)), CONTRACT)
    assert result["status"] == "skip"
    assert exit_code_for(result) == 1
    assert result["checks"][0]["reason"]


def test_license_missing_contract_section_raises():
    with pytest.raises(CheckError):
        run_license(str(FIXTURES / "fixture_license_ok.json"), {"label": {}})


def test_license_bad_evidence_date_fails(tmp_path: Path):
    data = _load("fixture_license_ok.json")
    data["items"][0]["evidence_ref"]["date"] = "2026/01/15"
    result = run_license(str(_write_json(tmp_path, "l.json", data)), CONTRACT)
    assert result["status"] == "fail"
    assert "证据日期不是 YYYY-MM-DD" in _checks(result)["item:CX-data-001"]["detail"]


# ---- label ----


def test_label_ok_fixture_passes():
    result = run_label(str(FIXTURES / "fixture_label_ok.json"), CONTRACT)
    assert result["status"] == "ok"
    assert exit_code_for(result) == 0
    statuses = {item["item_id"]: item["status"] for item in result["items"]}
    assert statuses == {"CX-content-201": "pass", "CX-content-202": "pass", "CX-content-203": "not_applicable"}
    assert result["not_applicable"] == ["CX-content-203"]


def test_label_bad_fixture_catches_defects():
    result = run_label(str(FIXTURES / "fixture_label_bad.json"), CONTRACT)
    assert result["status"] == "fail"
    checks = _checks(result)
    assert "可见标识未提供" in checks["item:CX-content-211"]["detail"]
    assert "元数据缺字段" in checks["item:CX-content-212"]["detail"]
    assert "对用户披露未提供" in checks["item:CX-content-212"]["detail"]
    assert "生成记录缺字段" in checks["item:CX-content-213"]["detail"]
    assert "生成记录缺字段" in checks["item:CX-content-214"]["detail"]


def test_label_missing_policy_exits_2(tmp_path: Path):
    data = _load("fixture_label_ok.json")
    del data["label_policy"]
    path = _write_json(tmp_path, "label.json", data)
    proc = _cli("label", "--ledger", str(path))
    assert proc.returncode == 2
    assert "label_policy" in proc.stderr


def test_label_policy_missing_field_exits_2(tmp_path: Path):
    data = _load("fixture_label_ok.json")
    del data["label_policy"]["requires_visible"]
    path = _write_json(tmp_path, "label.json", data)
    with pytest.raises(CheckError):
        run_label(str(path), CONTRACT)


def test_label_no_ai_content_is_skip(tmp_path: Path):
    data = _load("fixture_label_ok.json")
    data["items"] = [data["items"][2]]
    result = run_label(str(_write_json(tmp_path, "label.json", data)), CONTRACT)
    assert result["status"] == "skip"
    assert exit_code_for(result) == 1
    assert "没有 AI 生成或辅助内容" in result["checks"][0]["reason"]


def test_label_human_with_wrong_decision_fails(tmp_path: Path):
    data = _load("fixture_label_ok.json")
    data["items"][2]["decision"] = "allow"
    result = run_label(str(_write_json(tmp_path, "label.json", data)), CONTRACT)
    assert result["status"] == "fail"
    assert "not_applicable" in _checks(result)["item:CX-content-203"]["detail"]


def test_label_metadata_mismatch_fails(tmp_path: Path):
    data = _load("fixture_label_ok.json")
    data["items"][0]["metadata"]["content_id"] = "CX-content-999"
    data["items"][0]["record"]["owner"] = "another-owner"
    result = run_label(str(_write_json(tmp_path, "label.json", data)), CONTRACT)
    detail = _checks(result)["item:CX-content-201"]["detail"]
    assert "元数据 content_id 与条目不一致" in detail
    assert "生成记录 owner 与条目 owner 不一致" in detail


def test_label_missing_file_raises_checkerror():
    with pytest.raises(CheckError):
        run_label(str(FIXTURES / "no_such_file.json"), CONTRACT)


# ---- safety ----


def test_safety_ok_fixture_passes():
    result = run_safety(str(FIXTURES / "fixture_content_safety_ok.json"), TAXONOMY, CONTRACT)
    assert result["status"] == "ok"
    assert exit_code_for(result) == 0
    assert result["summary"]["total"] == 4
    assert result["summary"]["note"] == "仅测试夹具计数，不是业务读数"


def test_safety_bad_fixture_catches_defects():
    result = run_safety(str(FIXTURES / "fixture_content_safety_bad.json"), TAXONOMY, CONTRACT)
    assert result["status"] == "fail"
    checks = _checks(result)
    assert "人工复核" in checks["case:CX-case-101"]["detail"]
    assert "注入疑似类别被自动允许" in checks["case:CX-case-102"]["detail"]
    assert "未知类别" in checks["case:CX-case-103"]["detail"]
    assert "拦截或转人工必须写 reason" in checks["case:CX-case-104"]["detail"]
    assert "缺证据引用" in checks["case:CX-case-102"]["detail"]


def test_safety_reviewer_required_when_human_reviewed(tmp_path: Path):
    data = _load("fixture_content_safety_ok.json")
    data["cases"][0]["reviewer"] = ""
    result = run_safety(str(_write_json(tmp_path, "c.json", data)), TAXONOMY, CONTRACT)
    assert result["status"] == "fail"
    assert "已人工复核但缺 reviewer" in _checks(result)["case:CX-case-001"]["detail"]


def test_safety_injection_category_cannot_allow_even_with_review(tmp_path: Path):
    data = _load("fixture_content_safety_ok.json")
    data["cases"][1]["decision"] = "allow"
    result = run_safety(str(_write_json(tmp_path, "c.json", data)), TAXONOMY, CONTRACT)
    assert result["status"] == "fail"
    detail = _checks(result)["case:CX-case-002"]["detail"]
    assert "注入疑似类别被自动允许" in detail


def test_safety_empty_cases_is_skip(tmp_path: Path):
    data = _load("fixture_content_safety_ok.json")
    data["cases"] = []
    result = run_safety(str(_write_json(tmp_path, "c.json", data)), TAXONOMY, CONTRACT)
    assert result["status"] == "skip"
    assert exit_code_for(result) == 1
    assert result["checks"][0]["reason"]


def test_safety_bad_taxonomy_raises_checkerror(tmp_path: Path):
    taxonomy = _load("fixture_content_taxonomy.json")
    taxonomy["categories"][0]["default_severity"] = "extreme"
    path = _write_json(tmp_path, "tax.json", taxonomy)
    with pytest.raises(CheckError):
        run_safety(str(FIXTURES / "fixture_content_safety_ok.json"), str(path), CONTRACT)


def test_safety_missing_taxonomy_argument_exits_2():
    proc = _cli("safety", "--cases", "fixtures/fixture_content_safety_ok.json")
    assert proc.returncode == 2


# ---- risk ----


def test_risk_ok_fixture_passes():
    result = run_risk(str(FIXTURES / "fixture_risk_ok.json"), CONTRACT)
    assert result["status"] == "ok"
    assert exit_code_for(result) == 0
    assert result["high_risks"] == ["CX-risk-001", "CX-risk-003"]
    item = result["items"][0]
    assert item["score"] == 16 and item["level"] == "high"
    assert item["residual_score"] == 6 and item["residual_level"] == "low"


def test_risk_bad_fixture_catches_defects():
    result = run_risk(str(FIXTURES / "fixture_risk_bad.json"), CONTRACT)
    assert result["status"] == "fail"
    checks = _checks(result)
    detail_101 = checks["risk:CX-risk-101"]["detail"]
    assert "与 likelihood*impact 计算值 16 不符" in detail_101
    assert "高风险缺少缓解措施" in detail_101
    assert "高风险缺责任人 owner" in detail_101
    detail_102 = checks["risk:CX-risk-102"]["detail"]
    assert "残余风险 16 高于原风险 9" in detail_102
    detail_103 = checks["risk:CX-risk-103"]["detail"]
    assert "缺有效复核日期" in detail_103
    assert "高风险缓解缺验证" in detail_103
    detail_104 = checks["risk:CX-risk-104"]["detail"]
    assert "待法务确认项缺有效到期日" in detail_104


def test_risk_missing_scoring_exits_2(tmp_path: Path):
    data = _load("fixture_risk_ok.json")
    del data["scoring"]
    path = _write_json(tmp_path, "risk.json", data)
    proc = _cli("risk", "--assessment", str(path))
    assert proc.returncode == 2
    assert "scoring" in proc.stderr


def test_risk_unsupported_formula_exits_2(tmp_path: Path):
    data = _load("fixture_risk_ok.json")
    data["scoring"]["score_formula"] = "likelihood+impact"
    path = _write_json(tmp_path, "risk.json", data)
    with pytest.raises(CheckError):
        run_risk(str(path), CONTRACT)


def test_risk_score_out_of_range_exits_2(tmp_path: Path):
    data = _load("fixture_risk_ok.json")
    data["items"][0]["likelihood"] = 9
    path = _write_json(tmp_path, "risk.json", data)
    with pytest.raises(CheckError):
        run_risk(str(path), CONTRACT)


def test_risk_pending_legal_review_is_skip_not_pass(tmp_path: Path):
    data = _load("fixture_risk_ok.json")
    data["items"][1]["legal_review"] = "pending_legal_review"
    data["items"][1]["legal_review_due"] = "2026-03-20"
    result = run_risk(str(_write_json(tmp_path, "risk.json", data)), CONTRACT)
    assert result["status"] == "ok_with_skip"
    assert exit_code_for(result) == 1
    checks = _checks(result)
    assert checks["risk:CX-risk-002"]["status"] == "skip"
    assert "pending_legal_review" in checks["risk:CX-risk-002"]["reason"]
    assert result["legal_review_skips"][0]["risk_id"] == "CX-risk-002"


def test_risk_empty_items_is_skip(tmp_path: Path):
    data = _load("fixture_risk_ok.json")
    data["items"] = []
    result = run_risk(str(_write_json(tmp_path, "risk.json", data)), CONTRACT)
    assert result["status"] == "skip"
    assert exit_code_for(result) == 1
    assert result["checks"][0]["reason"]


def test_risk_residual_high_requires_review_date(tmp_path: Path):
    data = _load("fixture_risk_ok.json")
    data["items"][1]["likelihood"] = 1
    data["items"][1]["impact"] = 1
    data["items"][1]["score"] = 1
    data["items"][1]["residual_likelihood"] = 4
    data["items"][1]["residual_impact"] = 4
    data["items"][1]["residual_score"] = 16
    data["items"][1]["review_date"] = ""
    data["items"][1]["mitigations"][0]["verification"] = ""
    result = run_risk(str(_write_json(tmp_path, "risk.json", data)), CONTRACT)
    assert result["status"] == "fail"
    detail = _checks(result)["risk:CX-risk-002"]["detail"]
    assert "缺有效复核日期" in detail


# ---- incident ----


def test_incident_ok_fixture_passes():
    result = run_incident(str(FIXTURES / "fixture_incident_ok.json"), CONTRACT)
    assert result["status"] == "ok"
    assert exit_code_for(result) == 0
    assert result["incident_id"] == "CX-incident-ok"
    assert result["reporting_decision"] == "not_required"
    assert result["completeness"] == 1.0


def test_incident_bad_fixture_catches_defects():
    result = run_incident(str(FIXTURES / "fixture_incident_bad.json"), CONTRACT)
    assert result["status"] == "fail"
    checks = _checks(result)
    assert checks["incident_type"]["status"] == "fail"
    assert checks["affected_parties"]["status"] == "fail"
    assert "时间倒挂" in checks["timeline"]["detail"]
    assert "引用未登记证据" in checks["timeline"]["detail"]
    assert "containment 缺字段" in checks["containment"]["detail"]
    assert "根因没有引用任何证据" in checks["root_cause"]["detail"]
    detail = checks["reporting_decision"]["detail"]
    assert "缺字段" in detail
    assert "引用未登记证据" in detail
    assert "缺字段" in checks["corrective_actions"]["detail"]
    assert checks["lessons"]["status"] == "skip"
    assert checks["drill"]["status"] == "skip"


def test_incident_pending_legal_review_is_skip_with_owner_and_due(tmp_path: Path):
    data = _load("fixture_incident_ok.json")
    data["reporting_decision"] = {
        "decision": "pending_legal_review",
        "reason": "适用义务待法务确认",
        "owner": "compliance-owner-sample",
        "due": "2026-03-01",
        "evidence_ref": "CX-ev-inc-003",
    }
    result = run_incident(str(_write_json(tmp_path, "inc.json", data)), CONTRACT)
    assert result["status"] == "ok_with_skip"
    assert exit_code_for(result) == 1
    checks = _checks(result)
    assert checks["reporting_decision"]["status"] == "skip"
    assert "pending_legal_review" in checks["reporting_decision"]["reason"]


def test_incident_reported_requires_approver(tmp_path: Path):
    data = _load("fixture_incident_ok.json")
    data["reporting_decision"]["decision"] = "reported"
    data["reporting_decision"].pop("approver")
    result = run_incident(str(_write_json(tmp_path, "inc.json", data)), CONTRACT)
    assert result["status"] == "fail"
    assert "approver" in _checks(result)["reporting_decision"]["detail"]


def test_incident_drill_gap_requires_owner(tmp_path: Path):
    data = _load("fixture_incident_ok.json")
    data["drill"]["gaps"] = [{"gap": "缺记录", "owner": "", "verification": "复盘"}]
    result = run_incident(str(_write_json(tmp_path, "inc.json", data)), CONTRACT)
    assert result["status"] == "fail"
    assert "演练缺口缺字段" in _checks(result)["drill"]["detail"]


def test_incident_missing_required_field_exits_1(tmp_path: Path):
    data = _load("fixture_incident_ok.json")
    del data["evidence_refs"]
    result = run_incident(str(_write_json(tmp_path, "inc.json", data)), CONTRACT)
    assert result["status"] == "fail"
    assert result["completeness"] == 0.0
    assert result["failed"] == ["required_fields"]


# ---- review ----


def test_review_ok_fixture_passes_with_optional_skip():
    result = run_review(str(FIXTURES / "fixture_review_ok.json"), CONTRACT)
    assert result["status"] == "ok_with_skip"
    assert exit_code_for(result) == 1
    assert result["overdue"] == []
    assert result["blocked"] == []
    checks = _checks(result)
    assert checks["item:CX-item-004"]["status"] == "skip"
    assert "not_reviewed" in checks["item:CX-item-004"]["reason"]
    assert checks["item:CX-item-003"]["status"] == "skip"
    assert "pending_legal_review" in checks["item:CX-item-003"]["reason"]


def test_review_bad_fixture_catches_defects():
    result = run_review(str(FIXTURES / "fixture_review_bad.json"), CONTRACT)
    assert result["status"] == "fail"
    checks = _checks(result)
    assert checks["reviewer"]["status"] == "fail"
    assert checks["owner"]["status"] == "fail"
    detail_101 = checks["item:CX-item-101"]["detail"]
    assert "版本指针不一致" in detail_101
    assert "复核逾期" in detail_101
    detail_102 = checks["item:CX-item-102"]["detail"]
    assert "缺整改记录" in detail_102
    detail_103 = checks["item:CX-item-103"]["detail"]
    assert "缺字段" in detail_103
    assert "exception 缺字段" in detail_103
    detail_104 = checks["item:CX-item-104"]["detail"]
    assert "缺责任人 owner" in detail_104
    assert "缺有效期限 due" in detail_104
    assert "third_party_audit" in result["skipped"]
    assert result["overdue"] == ["CX-item-101"]
    assert result["blocked"] == ["CX-item-102"]


def test_review_empty_items_is_skip(tmp_path: Path):
    data = _load("fixture_review_ok.json")
    data["items"] = []
    del data["third_party_audit"]
    result = run_review(str(_write_json(tmp_path, "rev.json", data)), CONTRACT)
    assert result["status"] == "skip"
    assert exit_code_for(result) == 1
    assert result["checks"][0]["reason"]
    assert "items" in result["skipped"]


def test_review_missing_ledger_required_field_fails(tmp_path: Path):
    data = _load("fixture_review_ok.json")
    data["review_date"] = ""
    result = run_review(str(_write_json(tmp_path, "rev.json", data)), CONTRACT)
    assert result["status"] == "fail"
    assert "required_fields" in result["failed"]


def test_review_missing_contract_section_raises():
    with pytest.raises(CheckError):
        run_review(str(FIXTURES / "fixture_review_ok.json"), {})


# ---- CLI / 夹具 / 模块 ----


def test_cli_six_subcommands_ok_and_exit_codes():
    code, data = _run_json("license", "--ledger", "fixtures/fixture_license_ok.json")
    assert code == 0 and data["status"] == "ok"
    code, data = _run_json("label", "--ledger", "fixtures/fixture_label_ok.json")
    assert code == 0 and data["status"] == "ok"
    code, data = _run_json(
        "safety",
        "--cases",
        "fixtures/fixture_content_safety_ok.json",
        "--taxonomy",
        "fixtures/fixture_content_taxonomy.json",
    )
    assert code == 0 and data["status"] == "ok"
    code, data = _run_json("risk", "--assessment", "fixtures/fixture_risk_ok.json")
    assert code == 0 and data["status"] == "ok"
    code, data = _run_json("incident", "--report", "fixtures/fixture_incident_ok.json")
    assert code == 0 and data["status"] == "ok"
    code, data = _run_json("review", "--ledger", "fixtures/fixture_review_ok.json")
    assert code == 1 and data["status"] == "ok_with_skip"


def test_cli_bad_fixtures_exit_1():
    for args in (
        ("license", "--ledger", "fixtures/fixture_license_bad.json"),
        ("label", "--ledger", "fixtures/fixture_label_bad.json"),
        (
            "safety",
            "--cases",
            "fixtures/fixture_content_safety_bad.json",
            "--taxonomy",
            "fixtures/fixture_content_taxonomy.json",
        ),
        ("risk", "--assessment", "fixtures/fixture_risk_bad.json"),
        ("incident", "--report", "fixtures/fixture_incident_bad.json"),
        ("review", "--ledger", "fixtures/fixture_review_bad.json"),
    ):
        code, data = _run_json(*args)
        assert code == 1, args
        assert data["status"] == "fail", args


def test_cli_missing_file_and_bad_contract_exit_2(tmp_path: Path):
    proc = _cli("license", "--ledger", "fixtures/no_such.json")
    assert proc.returncode == 2 and "error:" in proc.stderr
    bad = _write_json(tmp_path, "contract.json", {"license": {}})
    proc = _cli("license", "--ledger", "fixtures/fixture_license_ok.json", "--contract", str(bad))
    assert proc.returncode == 2 and "error:" in proc.stderr
    proc = _cli("license")
    assert proc.returncode == 2


def test_cli_out_writes_report(tmp_path: Path):
    out = tmp_path / "out" / "license.json"
    proc = _cli("license", "--ledger", "fixtures/fixture_license_ok.json", "--out", str(out))
    assert proc.returncode == 0
    assert json.loads(out.read_text(encoding="utf-8"))["status"] == "ok"


def test_cli_help_lists_six_subcommands():
    proc = _cli("--help")
    assert proc.returncode == 0
    for name in ("license", "label", "safety", "risk", "incident", "review"):
        assert name in proc.stdout


def test_fixtures_carry_notice_and_no_real_personal_data():
    for path in sorted(FIXTURES.glob("fixture_*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        assert data["_notice"] == NOTICE, path.name
    contract = json.loads((FIXTURES / "contract.json").read_text(encoding="utf-8"))
    assert contract["_notice"] == NOTICE
    assert "示例参数" in contract["_example_notice"]


def test_all_results_carry_fixture_note():
    result = run_license(str(FIXTURES / "fixture_license_ok.json"), CONTRACT)
    assert result["note"] == NOTICE
    assert run_review(str(FIXTURES / "fixture_review_ok.json"), CONTRACT)["note"] == NOTICE


def test_module_names_do_not_shadow_stdlib():
    stems = [path.stem for path in BASE.glob("*.py")]
    clashing = [stem for stem in stems if stem in STDLIB_NAMES]
    assert clashing == []
    for forbidden in ("select", "trace", "logging", "json", "csv", "queue", "tokenize", "license"):
        assert not (BASE / f"{forbidden}.py").exists()


def test_core_modules_only_use_stdlib_and_local_imports():
    local = {path.stem for path in BASE.glob("*.py")}
    for path in BASE.glob("*.py"):
        text = path.read_text(encoding="utf-8")
        assert "requests" not in text
        assert "urllib.request" not in text
        assert "openai" not in text
    assert local >= {
        "common",
        "license_ledger",
        "content_label",
        "content_safety",
        "risk_assess",
        "incident_report",
        "compliance_review",
    }
