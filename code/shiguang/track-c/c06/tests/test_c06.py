"""C6 软件测试：串场演练（只读调用公共模块 compliance-risk）、缺陷副本演练与练习断言。

所有夹具均为**测试夹具，不是数据集；不用于业务读数/不进入案例圣经**；
规则、评分、策略与复核周期是示例参数，不是法律要求、不是合规结论、不是真实组织读数。
不联网、不调用法务数据库/监管系统/内容审核服务/模型 API、不使用 GPU。
这些是软件测试与离线校验，不是法律意见或合规结论。
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

BASE = Path(__file__).resolve().parents[1]
COMMON = BASE.parents[1] / "common" / "compliance-risk"
if str(BASE) not in sys.path:
    sys.path.insert(0, str(BASE))

import compliance_drill  # noqa: E402
import practice  # noqa: E402


def _skip_if_not_implemented(fn):
    try:
        return fn()
    except NotImplementedError as exc:
        pytest.skip(str(exc))


def test_drill_default_run_review_skip_is_ok_with_skip_exit_1():
    """默认夹具：五个 ok、review 为 ok_with_skip（待法务/未复核跳过）：整体 ok_with_skip，退 1。"""
    result = compliance_drill.run_drill()
    assert result["status"] == "ok_with_skip"
    assert compliance_drill.exit_code_for(result["status"]) == 1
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


def test_drill_clean_subset_is_ok_exit_0():
    result = compliance_drill.run_drill(["license", "label", "safety", "risk", "incident"])
    assert result["status"] == "ok"
    assert compliance_drill.exit_code_for(result["status"]) == 0
    assert result["summary"]["ok"] == 5
    assert result["summary"]["ok_with_skip"] == 0


def test_drill_defects_fail_exit_1(tmp_path: Path):
    copied = compliance_drill.prepare_defects(tmp_path)
    for key in ("license", "label", "safety_cases", "risk", "incident", "review"):
        assert Path(copied[key]).exists()
    result = compliance_drill.run_drill(
        compliance_drill.ALL_STAGES,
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
    for stage in compliance_drill.ALL_STAGES:
        assert by_stage[stage]["status"] == "fail", stage
        assert by_stage[stage]["returncode"] == 1, stage
    assert by_stage["license"]["item_count"] == 5
    assert by_stage["safety"]["case_count"] == 4
    assert by_stage["incident"]["incident_id"] == "CX-incident-bad"
    assert by_stage["review"]["overdue"] == ["CX-item-101"]
    assert by_stage["review"]["blocked"] == ["CX-item-102"]
    assert "third_party_audit" in by_stage["review"]["skipped"]
    assert result["status"] == "fail"
    assert compliance_drill.exit_code_for(result["status"]) == 1


def test_defects_copies_do_not_touch_source(tmp_path: Path):
    source = COMMON / "fixtures" / "fixture_license_bad.json"
    before = source.read_text(encoding="utf-8")
    copied = compliance_drill.prepare_defects(tmp_path)
    path = Path(copied["license"])
    path.write_text(path.read_text(encoding="utf-8"), encoding="utf-8")
    assert source.read_text(encoding="utf-8") == before


def test_drill_missing_input_is_error_exit_2():
    result = compliance_drill.run_drill(["license"], {"license": str(BASE / "out" / "does_not_exist.json")})
    assert result["status"] == "error"
    assert compliance_drill.exit_code_for(result["status"]) == 2
    assert result["stages"][0]["returncode"] == 2


def test_drill_unknown_stage_raises():
    with pytest.raises(ValueError):
        compliance_drill.run_drill(["not_a_stage"])


def test_drill_relative_path_resolves_from_caller_cwd():
    rel = "../../common/compliance-risk/fixtures/fixture_license_bad.json"
    result = compliance_drill.run_drill(["license"], {"license": rel}, cwd=BASE)
    assert result["status"] == "fail"
    assert result["stages"][0]["returncode"] == 1


def test_overall_status_rules():
    assert compliance_drill.overall_status([{"status": "ok", "returncode": 0}]) == "ok"
    assert (
        compliance_drill.overall_status(
            [{"status": "ok", "returncode": 0}, {"status": "ok_with_skip", "returncode": 1}]
        )
        == "ok_with_skip"
    )
    assert compliance_drill.overall_status([{"status": "skip", "returncode": 1}]) == "skip"
    assert (
        compliance_drill.overall_status([{"status": "fail", "returncode": 1}, {"status": "ok", "returncode": 0}])
        == "fail"
    )
    assert (
        compliance_drill.overall_status([{"status": "error", "returncode": 2}, {"status": "fail", "returncode": 1}])
        == "error"
    )
    assert compliance_drill.exit_code_for("ok") == 0
    assert compliance_drill.exit_code_for("ok_with_skip") == 1
    assert compliance_drill.exit_code_for("skip") == 1
    assert compliance_drill.exit_code_for("fail") == 1
    assert compliance_drill.exit_code_for("error") == 2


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


def test_label_missing_fields_assertions():
    policy = {
        "requires_visible": True,
        "requires_metadata": True,
        "requires_disclosure": True,
        "requires_record": True,
    }
    good = {
        "source_type": "ai_generated",
        "visible_label": {"present": True, "text": "本内容由 AI 生成"},
        "metadata": {"ai_generated": True, "content_id": "CX-c-1", "source_type": "ai_generated"},
        "disclosure": {"present": True, "text": "页面说明"},
        "record": {"content_ref": "CX-c-1"},
    }
    assert _skip_if_not_implemented(lambda: practice.label_missing_fields(good, policy)) == []
    human = {"source_type": "human", "visible_label": {"present": False, "text": ""}}
    assert practice.label_missing_fields(human, policy) == []
    missing = {
        "source_type": "ai_generated",
        "visible_label": {"present": False, "text": ""},
        "metadata": {"ai_generated": True, "content_id": "CX-c-9", "source_type": "ai_generated"},
        "disclosure": {"present": False, "text": ""},
        "record": {},
    }
    assert practice.label_missing_fields(missing, policy) == ["visible_label", "disclosure", "record"]
    relaxed = {**policy, "requires_visible": False, "requires_disclosure": False, "requires_record": False}
    assert practice.label_missing_fields(missing, relaxed) == []
    with pytest.raises(ValueError):
        practice.label_missing_fields({"visible_label": {"present": True, "text": "x"}}, policy)
    with pytest.raises(ValueError):
        practice.label_missing_fields(good, {"requires_visible": True})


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


def test_review_needs_action_assertions():
    base = {
        "status": "pass",
        "next_review_due": "2026-06-01",
        "asset_version": "v2",
        "evidence_ref": {"ref": "CX-ev-rev-001", "version": "v2"},
        "exception": None,
    }
    assert _skip_if_not_implemented(lambda: practice.review_needs_action(base, "2026-03-01")) == []
    assert practice.review_needs_action({**base, "next_review_due": "2026-02-15"}, "2026-03-01") == ["overdue"]
    assert practice.review_needs_action(
        {**base, "evidence_ref": {"ref": "CX-ev-rev-001", "version": "v1"}}, "2026-03-01"
    ) == ["version_mismatch"]
    bad_exception = {"reason": "临时例外", "compensating_control": "", "approver": "", "expires_at": ""}
    assert practice.review_needs_action({**base, "exception": bad_exception}, "2026-03-01") == ["exception_incomplete"]
    both = {
        **base,
        "next_review_due": "2026-02-15",
        "evidence_ref": {"ref": "CX-ev-rev-001", "version": "v1"},
    }
    assert practice.review_needs_action(both, "2026-03-01") == ["overdue", "version_mismatch"]
    with pytest.raises(ValueError):
        practice.review_needs_action({"status": "pass", "evidence_ref": {"ref": "x", "version": "v1"}}, "2026-03-01")
    with pytest.raises(ValueError):
        practice.review_needs_action({**base, "evidence_ref": "CX-ev-rev-001"}, "2026-03-01")
