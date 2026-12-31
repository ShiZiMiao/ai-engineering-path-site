"""A16 软件测试：上线前串场演练（只读调用公共模块 compliance-risk）、缺陷副本、launch-review 建议。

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

import app_compliance  # noqa: E402


def test_review_default_run_review_skip_is_ok_with_skip_exit_1():
    """默认夹具：五个 ok、review 为 ok_with_skip（待法务/未复核跳过）：整体 ok_with_skip，退 1。"""
    result = app_compliance.run_review()
    assert result["status"] == "ok_with_skip"
    assert app_compliance.exit_code_for(result["status"]) == 1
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
    result = app_compliance.run_review(["license", "label", "safety", "risk", "incident"])
    assert result["status"] == "ok"
    assert app_compliance.exit_code_for(result["status"]) == 0
    assert result["summary"]["ok"] == 5
    assert result["summary"]["ok_with_skip"] == 0


def test_review_defects_fail_exit_1(tmp_path: Path):
    copied = app_compliance.prepare_defects(tmp_path)
    for key in ("license", "label", "safety_cases", "risk", "incident", "review"):
        assert Path(copied[key]).exists()
    result = app_compliance.run_review(
        app_compliance.ALL_STAGES,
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
    for stage in app_compliance.ALL_STAGES:
        assert by_stage[stage]["status"] == "fail", stage
        assert by_stage[stage]["returncode"] == 1, stage
    assert by_stage["license"]["item_count"] == 5
    assert by_stage["safety"]["case_count"] == 4
    assert by_stage["incident"]["incident_id"] == "CX-incident-bad"
    assert by_stage["review"]["overdue"] == ["CX-item-101"]
    assert by_stage["review"]["blocked"] == ["CX-item-102"]
    assert "third_party_audit" in by_stage["review"]["skipped"]
    assert result["status"] == "fail"
    assert app_compliance.exit_code_for(result["status"]) == 1


def test_defects_copies_do_not_touch_source(tmp_path: Path):
    source = COMMON / "fixtures" / "fixture_license_bad.json"
    before = source.read_text(encoding="utf-8")
    copied = app_compliance.prepare_defects(tmp_path)
    path = Path(copied["license"])
    path.write_text(path.read_text(encoding="utf-8"), encoding="utf-8")
    assert source.read_text(encoding="utf-8") == before


def test_review_missing_input_is_error_exit_2():
    result = app_compliance.run_review(["license"], {"license": str(BASE / "out" / "does_not_exist.json")})
    assert result["status"] == "error"
    assert app_compliance.exit_code_for(result["status"]) == 2
    assert result["stages"][0]["returncode"] == 2


def test_review_unknown_stage_raises():
    with pytest.raises(ValueError):
        app_compliance.run_review(["not_a_stage"])


def test_review_relative_path_resolves_from_caller_cwd():
    rel = "../../common/compliance-risk/fixtures/fixture_license_bad.json"
    result = app_compliance.run_review(["license"], {"license": rel}, cwd=BASE)
    assert result["status"] == "fail"
    assert result["stages"][0]["returncode"] == 1


def test_overall_status_rules():
    assert app_compliance.overall_status([{"status": "ok", "returncode": 0}]) == "ok"
    assert (
        app_compliance.overall_status([{"status": "ok", "returncode": 0}, {"status": "ok_with_skip", "returncode": 1}])
        == "ok_with_skip"
    )
    assert app_compliance.overall_status([{"status": "skip", "returncode": 1}]) == "skip"
    assert (
        app_compliance.overall_status([{"status": "fail", "returncode": 1}, {"status": "ok", "returncode": 0}])
        == "fail"
    )
    assert (
        app_compliance.overall_status([{"status": "error", "returncode": 2}, {"status": "fail", "returncode": 1}])
        == "error"
    )
    assert app_compliance.exit_code_for("ok") == 0
    assert app_compliance.exit_code_for("ok_with_skip") == 1
    assert app_compliance.exit_code_for("skip") == 1
    assert app_compliance.exit_code_for("fail") == 1
    assert app_compliance.exit_code_for("error") == 2


def test_launch_review_default_is_pending_confirmation(tmp_path: Path):
    copied = app_compliance.prepare_launch_review(tmp_path)
    result = app_compliance.run_launch_review(copied)
    assert result["recommendation"] == "pending_confirmation"
    assert result["status"] == "ok_with_skip"
    assert app_compliance.exit_code_for(result["status"]) == 1
    assert "工程自检通过≠合规结论" in result["example_notice"]
    assert "A13 发布门" in result["example_notice"]
    assert "工程自检通过≠合规结论" in result["suggestion"]
    assert "A13 发布门" in result["suggestion"]


def test_launch_recommendation_all_ok_only_human_gate():
    all_ok = [{"status": "ok", "returncode": 0} for _ in app_compliance.ALL_STAGES]
    assert app_compliance.launch_recommendation(all_ok) == "all_ok_requires_human_gate"


def test_launch_recommendation_other_branches():
    assert app_compliance.launch_recommendation([{"status": "fail", "returncode": 1}]) == "blocked"
    assert app_compliance.launch_recommendation([{"status": "skip", "returncode": 1}]) == "pending_confirmation"
    assert app_compliance.launch_recommendation([{"status": "error", "returncode": 2}]) == "error"
    assert app_compliance.launch_recommendation([]) == "error"


def test_launch_keep_requires_existing_copies(tmp_path: Path):
    with pytest.raises(FileNotFoundError):
        app_compliance.prepare_launch_review(tmp_path, keep=True)


def test_launch_keep_preserves_manual_edits(tmp_path: Path):
    copied = app_compliance.prepare_launch_review(tmp_path)
    ledger = Path(copied["fixture_license_ok.json"])
    ledger.write_text(ledger.read_text(encoding="utf-8").replace('"verified"', '"unknown"', 1), encoding="utf-8")
    app_compliance.prepare_launch_review(tmp_path, keep=True)
    assert '"unknown"' in ledger.read_text(encoding="utf-8")


def test_keep_launch_review_requires_launch_review_mode():
    code = app_compliance.main(["--mode", "run", "--keep-launch-review", "--out", str(BASE / "out" / "x.json")])
    assert code == 2


def test_launch_review_summary_file_written(tmp_path: Path):
    launch_dir = tmp_path / "launch-review"
    out_path = tmp_path / "out.json"
    code = app_compliance.main(
        ["--mode", "launch-review", "--launch-review-dir", str(launch_dir), "--out", str(out_path)]
    )
    assert code == 1
    summary = launch_dir / "summary.json"
    assert summary.exists()
    payload = json.loads(summary.read_text(encoding="utf-8"))
    assert payload["recommendation"] == "pending_confirmation"
    assert payload["note"] == app_compliance.EXAMPLE_NOTICE
    assert "工程自检通过≠合规结论" in payload["suggestion"]
    assert "A13 发布门" in payload["suggestion"]
    assert json.loads(out_path.read_text(encoding="utf-8"))["mode"] == "launch-review"


def test_launch_review_mode_rejects_explicit_stages(tmp_path: Path):
    launch_dir = tmp_path / "launch-review"
    code = app_compliance.main(
        ["--mode", "launch-review", "--stages", "license", "--launch-review-dir", str(launch_dir)]
    )
    assert code == 2
    assert not (launch_dir / "summary.json").exists()
