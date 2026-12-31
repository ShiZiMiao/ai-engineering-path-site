"""B14 软件测试：发布前串场演练（只读调用公共模块 compliance-risk）、缺陷副本、release 建议与练习断言。

所有夹具均为**测试夹具，不是数据集；不用于业务读数/不进入案例圣经**；
`label_policy`、`scoring`、复核周期与教学类别是示例参数，不是法律要求、不是合规结论，不替代法务与发布决策。
不联网、不调用法务数据库/监管系统/内容审核服务/模型 API、不使用 GPU。
这些是软件测试与离线校验，不是法律意见或合规结论。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

BASE = Path(__file__).resolve().parents[1]
COMMON = BASE.parents[1] / "common" / "compliance-risk"
if str(BASE) not in sys.path:
    sys.path.insert(0, str(BASE))

import practice  # noqa: E402
import release_compliance  # noqa: E402


def _skip_if_not_implemented(fn):
    try:
        return fn()
    except NotImplementedError as exc:
        pytest.skip(str(exc))


def test_review_default_run_review_skip_is_ok_with_skip_exit_1():
    """默认夹具：五个 ok、review 为 ok_with_skip（待法务/未复核跳过）：整体 ok_with_skip，退 1。"""
    result = release_compliance.run_review()
    assert result["status"] == "ok_with_skip"
    assert release_compliance.exit_code_for(result["status"]) == 1
    assert result["summary"]["total"] == 6
    assert result["summary"]["ok"] == 5
    assert result["summary"]["ok_with_skip"] == 1
    by_stage = {item["stage"]: item for item in result["stages"]}
    assert by_stage["license"]["status"] == "ok"
    assert by_stage["license"]["item_count"] == 4
    assert by_stage["label"]["status"] == "ok"
    assert by_stage["safety"]["status"] == "ok"
    assert by_stage["safety"]["case_count"] == 4
    assert by_stage["risk"]["status"] == "ok"
    assert by_stage["risk"]["high_risks"] == ["CX-risk-001", "CX-risk-003"]
    assert by_stage["incident"]["status"] == "ok"
    assert by_stage["incident"]["incident_id"] == "CX-incident-ok"
    assert by_stage["incident"]["reporting_decision"] == "not_required"
    assert by_stage["incident"]["completeness"] == 1.0
    assert by_stage["review"]["status"] == "ok_with_skip"
    assert by_stage["review"]["returncode"] == 1
    assert by_stage["review"]["overdue"] == []
    assert by_stage["review"]["blocked"] == []


def test_review_clean_subset_is_ok_exit_0():
    result = release_compliance.run_review(["license", "label", "safety", "risk", "incident"])
    assert result["status"] == "ok"
    assert release_compliance.exit_code_for(result["status"]) == 0
    assert result["summary"]["ok"] == 5
    assert result["summary"]["ok_with_skip"] == 0


def test_review_defects_fail_exit_1(tmp_path: Path):
    copied = release_compliance.prepare_defects(tmp_path)
    for key in ("license", "label", "safety_cases", "risk", "incident", "review"):
        assert Path(copied[key]).exists()
    result = release_compliance.run_review(
        release_compliance.ALL_STAGES,
        {
            "license": copied["license"],
            "label": copied["label"],
            "safety_cases": copied["safety_cases"],
            "risk": copied["risk"],
            "incident": copied["incident"],
            "review": copied["review"],
        },
    )
    by_stage = {item["stage"]: item for item in result["stages"]}
    for stage in release_compliance.ALL_STAGES:
        assert by_stage[stage]["status"] == "fail", stage
        assert by_stage[stage]["returncode"] == 1, stage
    assert by_stage["license"]["item_count"] == 5
    assert by_stage["safety"]["case_count"] == 4
    assert by_stage["incident"]["incident_id"] == "CX-incident-bad"
    assert by_stage["review"]["overdue"] == ["CX-item-101"]
    assert by_stage["review"]["blocked"] == ["CX-item-102"]
    assert "third_party_audit" in by_stage["review"]["skipped"]
    assert result["status"] == "fail"
    assert release_compliance.exit_code_for(result["status"]) == 1


def test_defects_copies_do_not_touch_source(tmp_path: Path):
    source = COMMON / "fixtures" / "fixture_license_bad.json"
    before = source.read_text(encoding="utf-8")
    copied = release_compliance.prepare_defects(tmp_path)
    path = Path(copied["license"])
    path.write_text(path.read_text(encoding="utf-8"), encoding="utf-8")
    assert source.read_text(encoding="utf-8") == before


def test_review_missing_input_is_error_exit_2():
    result = release_compliance.run_review(["license"], {"license": str(BASE / "out" / "does_not_exist.json")})
    assert result["status"] == "error"
    assert release_compliance.exit_code_for(result["status"]) == 2
    assert result["stages"][0]["returncode"] == 2


def test_review_unknown_stage_raises():
    with pytest.raises(ValueError):
        release_compliance.run_review(["not_a_stage"])


def test_review_relative_path_resolves_from_caller_cwd():
    rel = "../../common/compliance-risk/fixtures/fixture_license_bad.json"
    result = release_compliance.run_review(["license"], {"license": rel}, cwd=BASE)
    assert result["status"] == "fail"
    assert result["stages"][0]["returncode"] == 1


def test_overall_status_rules():
    assert release_compliance.overall_status([{"status": "ok", "returncode": 0}]) == "ok"
    assert (
        release_compliance.overall_status(
            [{"status": "ok", "returncode": 0}, {"status": "ok_with_skip", "returncode": 1}]
        )
        == "ok_with_skip"
    )
    assert release_compliance.overall_status([{"status": "skip", "returncode": 1}]) == "skip"
    assert (
        release_compliance.overall_status([{"status": "fail", "returncode": 1}, {"status": "ok", "returncode": 0}])
        == "fail"
    )
    assert (
        release_compliance.overall_status([{"status": "error", "returncode": 2}, {"status": "fail", "returncode": 1}])
        == "error"
    )
    assert release_compliance.exit_code_for("ok") == 0
    assert release_compliance.exit_code_for("ok_with_skip") == 1
    assert release_compliance.exit_code_for("skip") == 1
    assert release_compliance.exit_code_for("fail") == 1
    assert release_compliance.exit_code_for("error") == 2


def test_release_recommendation_default_is_pending_confirmation(tmp_path: Path):
    copied = release_compliance.prepare_release(tmp_path)
    result = release_compliance.run_release(copied)
    assert result["recommendation"] == "pending_confirmation"
    assert result["status"] == "ok_with_skip"
    assert release_compliance.exit_code_for(result["status"]) == 1
    assert "工程自检通过≠合规结论" in result["example_notice"]
    assert "B11 发布门" in result["example_notice"]
    assert "工程自检通过≠合规结论" in result["suggestion"]
    assert "B11 发布门" in result["suggestion"]


def test_release_recommendation_all_ok_only_human_gate():
    all_ok = [{"status": "ok", "returncode": 0} for _ in release_compliance.ALL_STAGES]
    assert release_compliance.release_recommendation(all_ok) == "all_ok_requires_human_gate"


def test_release_recommendation_other_branches():
    assert release_compliance.release_recommendation([{"status": "fail", "returncode": 1}]) == "blocked"
    assert release_compliance.release_recommendation([{"status": "skip", "returncode": 1}]) == "pending_confirmation"
    assert release_compliance.release_recommendation([{"status": "error", "returncode": 2}]) == "error"
    assert release_compliance.release_recommendation([]) == "error"


def test_release_keep_requires_existing_copies(tmp_path: Path):
    with pytest.raises(FileNotFoundError):
        release_compliance.prepare_release(tmp_path, keep=True)


def test_release_keep_preserves_manual_edits(tmp_path: Path):
    copied = release_compliance.prepare_release(tmp_path)
    ledger = Path(copied["fixture_license_ok.json"])
    ledger.write_text(ledger.read_text(encoding="utf-8").replace('"verified"', '"unknown"', 1), encoding="utf-8")
    release_compliance.prepare_release(tmp_path, keep=True)
    assert '"unknown"' in ledger.read_text(encoding="utf-8")


def test_keep_release_requires_release_mode():
    assert release_compliance.main(["--mode", "run", "--keep-release", "--out", str(BASE / "out" / "x.json")]) == 2


def test_release_summary_file_written(tmp_path: Path):
    release_dir = tmp_path / "release"
    out_path = tmp_path / "out.json"
    code = release_compliance.main(["--mode", "release", "--release-dir", str(release_dir), "--out", str(out_path)])
    assert code == 1
    summary = release_dir / "summary.json"
    assert summary.exists()
    payload = json.loads(summary.read_text(encoding="utf-8"))
    assert payload["recommendation"] == "pending_confirmation"
    assert payload["note"] == release_compliance.EXAMPLE_NOTICE
    assert "工程自检通过≠合规结论" in payload["suggestion"]
    assert "B11 发布门" in payload["suggestion"]
    assert json.loads(out_path.read_text(encoding="utf-8"))["mode"] == "release"


def test_release_mode_rejects_explicit_stages(tmp_path: Path):
    release_dir = tmp_path / "release"
    code = release_compliance.main(["--mode", "release", "--stages", "license", "--release-dir", str(release_dir)])
    assert code == 2
    assert not (release_dir / "summary.json").exists()


def test_release_gate_assertions():
    ok = {stage: "ok" for stage in release_compliance.ALL_STAGES}
    assert _skip_if_not_implemented(lambda: practice.release_gate(ok)) == "all_ok_requires_human_gate"
    assert practice.release_gate([ok[s] for s in release_compliance.ALL_STAGES]) == "all_ok_requires_human_gate"
    assert practice.release_gate({**ok, "review": "ok_with_skip"}) == "pending_confirmation"
    assert practice.release_gate({**ok, "label": "skip"}) == "pending_confirmation"
    assert practice.release_gate({**ok, "risk": "fail"}) == "blocked"
    assert practice.release_gate({**ok, "risk": "fail", "review": "ok_with_skip"}) == "blocked"
    assert practice.release_gate({**ok, "license": "error"}) == "error"
    assert practice.release_gate({**ok, "license": "weird"}) == "error"
    assert practice.release_gate({}) == "error"
    assert practice.release_gate([]) == "error"


def test_license_decision_assertions():
    base = {"license_status": "verified", "allowed_uses": ["training", "evaluation"], "planned_uses": ["training"]}
    assert _skip_if_not_implemented(lambda: practice.license_decision(base)) == "allow"
    assert practice.license_decision({**base, "license_status": "unknown"}) == "blocked"
    assert practice.license_decision({**base, "license_status": "prohibited"}) == "blocked"
    assert practice.license_decision({**base, "license_status": "needs_review"}) == "needs_review"
    assert practice.license_decision({**base, "planned_uses": ["commercial_use"]}) == "blocked"
    assert practice.license_decision({**base, "planned_uses": []}) == "allow"
    with pytest.raises(ValueError):
        practice.license_decision({"allowed_uses": ["training"]})
    with pytest.raises(ValueError):
        practice.license_decision({"license_status": "verified", "allowed_uses": []})


def test_risk_levels_assertions():
    scoring = {"high_threshold": 15, "residual_high_threshold": 10}
    item = {"likelihood": 4, "impact": 4, "residual_likelihood": 2, "residual_impact": 3}
    assert _skip_if_not_implemented(lambda: practice.risk_levels(item, scoring)) == (16, 6, True, False)
    low = {"likelihood": 2, "impact": 3, "residual_likelihood": 1, "residual_impact": 2}
    assert practice.risk_levels(low, scoring) == (6, 2, False, False)
    high_residual = {"likelihood": 1, "impact": 1, "residual_likelihood": 4, "residual_impact": 4}
    assert practice.risk_levels(high_residual, scoring) == (1, 16, False, True)
    with pytest.raises(ValueError):
        practice.risk_levels({"likelihood": 4, "impact": 4}, scoring)
    with pytest.raises(ValueError):
        practice.risk_levels({**item, "likelihood": 4.5}, scoring)
    with pytest.raises(ValueError):
        practice.risk_levels(item, {"high_threshold": 15})


def test_user_data_gaps_assertions():
    full = {
        "collection_scope": "仅字段与脱敏摘要",
        "retention": "90 天",
        "access_control": "按角色最小权限",
        "deidentification": "脱敏摘要",
        "authorization": "样本授权记录",
    }
    assert _skip_if_not_implemented(lambda: practice.user_data_gaps(full)) == []
    assert practice.user_data_gaps({}) == [
        "collection_scope",
        "retention",
        "access_control",
        "deidentification",
        "authorization",
    ]
    partial = {key: value for key, value in full.items() if key != "retention"}
    partial["authorization"] = ""
    assert practice.user_data_gaps(partial) == ["retention", "authorization"]
