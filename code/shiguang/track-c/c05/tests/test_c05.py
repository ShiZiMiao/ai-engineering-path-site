"""C5 软件测试：串场演练（只读调用公共模块 monitoring-mlops）、缺陷副本演练与练习断言。

所有夹具均为**测试夹具，不是数据集；不用于业务读数/不作为案例数据引用**；
SLO、阈值、窗口、分桶是示例参数，不是 SLO 承诺、不是实测、不是平台事故/读数。
不联网、不调用 APM/日志/追踪/告警/MLOps 平台、不使用 GPU。
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

BASE = Path(__file__).resolve().parents[1]
COMMON = BASE.parents[1] / "common" / "monitoring-mlops"
if str(BASE) not in sys.path:
    sys.path.insert(0, str(BASE))

import monitoring_drill  # noqa: E402
import practice  # noqa: E402


def _skip_if_not_implemented(fn):
    try:
        return fn()
    except NotImplementedError as exc:
        pytest.skip(str(exc))


def test_drill_default_run_shows_fail_and_skip_exit_1():
    """默认夹具里 alerts 有一条 firing、drift 缺标签 skip：整体 fail，退 1（跳过不算通过）。"""
    result = monitoring_drill.run_drill()
    assert result["status"] == "fail"
    assert monitoring_drill.exit_code_for(result["status"]) == 1
    assert result["summary"]["total"] == 6
    by_stage = {item["stage"]: item for item in result["stages"]}
    assert by_stage["trace"]["status"] == "ok"
    assert by_stage["trace"]["trace_count"] == 2
    assert by_stage["trace"]["error_trace_count"] == 1
    assert "MX-s2-05" in by_stage["trace"]["first_error_spans"]
    assert by_stage["metrics"]["status"] == "ok"
    assert by_stage["metrics"]["window_count"] == 2
    assert by_stage["alerts"]["status"] == "fail"
    assert by_stage["alerts"]["rule_states"]["MX-rule-error-rate"] == "firing"
    assert by_stage["alerts"]["rule_states"]["MX-rule-tool-timeout"] == "skip"
    assert by_stage["drift"]["status"] == "ok_with_skip"
    assert by_stage["drift"]["returncode"] == 1
    assert by_stage["drift"]["label_quality_status"] == "skip"
    assert by_stage["gate"]["status"] == "ok"
    assert by_stage["gate"]["gate_passed"] is True
    assert by_stage["incident"]["status"] == "ok"


def test_drill_clean_subset_is_ok_exit_0():
    result = monitoring_drill.run_drill(["trace", "metrics", "gate", "incident"])
    assert result["status"] == "ok"
    assert monitoring_drill.exit_code_for(result["status"]) == 0
    assert result["summary"]["ok"] == 4


def test_drill_defects_fail_and_skip_exit_1(tmp_path: Path):
    copied = monitoring_drill.prepare_defects(tmp_path)
    for key in ("logs", "metrics", "rules", "observations", "baseline", "current", "bundle", "incident"):
        assert Path(copied[key]).exists()
    result = monitoring_drill.run_drill(
        ["trace", "metrics", "drift", "gate", "incident"],
        {
            "logs": copied["logs"],
            "metrics": copied["metrics"],
            "baseline": copied["baseline"],
            "current": copied["current"],
            "bundle": copied["bundle"],
            "incident": copied["incident"],
        },
    )
    by_stage = {item["stage"]: item for item in result["stages"]}
    assert by_stage["trace"]["status"] == "fail"
    assert by_stage["trace"]["returncode"] == 1
    assert "required_fields" in by_stage["trace"]["failed"]
    assert by_stage["metrics"]["status"] == "fail"
    assert "window_gaps" in by_stage["metrics"]["failed"]
    assert by_stage["drift"]["status"] == "fail"
    assert by_stage["drift"]["review_required"] is True
    assert by_stage["gate"]["status"] == "fail"
    assert by_stage["gate"]["gate_passed"] is False
    assert by_stage["incident"]["status"] == "fail"
    assert result["status"] == "fail"
    assert monitoring_drill.exit_code_for(result["status"]) == 1


def test_defects_copies_do_not_touch_source(tmp_path: Path):
    source = COMMON / "fixtures" / "fixture_logs_broken.jsonl"
    before = source.read_text(encoding="utf-8")
    copied = monitoring_drill.prepare_defects(tmp_path)
    logs_path = Path(copied["logs"])
    logs_path.write_text(logs_path.read_text(encoding="utf-8"), encoding="utf-8")
    assert source.read_text(encoding="utf-8") == before


def test_drill_missing_input_is_error_exit_2():
    result = monitoring_drill.run_drill(["trace"], {"logs": str(BASE / "out" / "does_not_exist.jsonl")})
    assert result["status"] == "error"
    assert monitoring_drill.exit_code_for(result["status"]) == 2
    assert result["stages"][0]["returncode"] == 2


def test_drill_unknown_stage_raises():
    with pytest.raises(ValueError):
        monitoring_drill.run_drill(["not_a_stage"])


def test_drill_relative_path_resolves_from_caller_cwd():
    rel = "../../common/monitoring-mlops/fixtures/fixture_logs_broken.jsonl"
    result = monitoring_drill.run_drill(["trace"], {"logs": rel}, cwd=BASE)
    assert result["status"] == "fail"
    assert result["stages"][0]["returncode"] == 1


def test_overall_status_rules():
    assert monitoring_drill.overall_status([{"status": "ok", "returncode": 0}]) == "ok"
    assert (
        monitoring_drill.overall_status(
            [{"status": "ok", "returncode": 0}, {"status": "ok_with_skip", "returncode": 1}]
        )
        == "ok_with_skip"
    )
    assert monitoring_drill.overall_status([{"status": "skip", "returncode": 1}]) == "skip"
    assert (
        monitoring_drill.overall_status([{"status": "fail", "returncode": 1}, {"status": "ok", "returncode": 0}])
        == "fail"
    )
    assert (
        monitoring_drill.overall_status([{"status": "error", "returncode": 2}, {"status": "fail", "returncode": 1}])
        == "error"
    )
    assert monitoring_drill.exit_code_for("ok") == 0
    assert monitoring_drill.exit_code_for("ok_with_skip") == 1
    assert monitoring_drill.exit_code_for("skip") == 1
    assert monitoring_drill.exit_code_for("fail") == 1
    assert monitoring_drill.exit_code_for("error") == 2


def test_triage_symptom_assertions():
    assert _skip_if_not_implemented(lambda: practice.triage_symptom("missing_request_log")) == "id_and_sampling"
    assert practice.triage_symptom("trace_broken") == "propagation_and_parent"
    assert practice.triage_symptom("metric_log_mismatch") == "clock_window_sampling"
    assert practice.triage_symptom("alert_storm") == "rules_dedup_silence"
    assert practice.triage_symptom("alert_missed") == "threshold_window_observations"
    assert practice.triage_symptom("rollback_still_alerting") == "version_and_config"
    with pytest.raises(ValueError):
        practice.triage_symptom("unknown")


def test_error_budget_assertions():
    consumed, remaining = _skip_if_not_implemented(
        lambda: practice.error_budget({"target": 0.99, "total": 1000, "bad": 4})
    )
    assert consumed == 0.4
    assert remaining == 0.6
    consumed, remaining = practice.error_budget({"target": 0.99, "total": 1000, "bad": 12})
    assert consumed == 1.2
    assert remaining == -0.2
    with pytest.raises(ValueError):
        practice.error_budget({"target": 0.99, "total": 0, "bad": 0})
    with pytest.raises(ValueError):
        practice.error_budget({"target": 1.0, "total": 10, "bad": 0})
    with pytest.raises(ValueError):
        practice.error_budget({"target": 0.99, "bad": 0})


def test_gate_blocks_release_assertions():
    ok = {
        "eval_gate": {"status": "pass", "evidence_ref": "out/eval.json"},
        "regression_gate": {"status": "pass", "evidence_ref": "out/reg.json"},
    }
    _skip_if_not_implemented(lambda: practice.gate_blocks_release(ok))
    assert practice.gate_blocks_release(ok) == (False, [])
    blocked, reasons = practice.gate_blocks_release(
        {**ok, "regression_gate": {"status": "skip", "evidence_ref": "out/reg.json"}}
    )
    assert blocked is True and reasons
    blocked, reasons = practice.gate_blocks_release(
        {**ok, "eval_gate": {"status": "fail", "evidence_ref": "out/eval.json"}}
    )
    assert blocked is True and reasons
    blocked, reasons = practice.gate_blocks_release({**ok, "regression_gate": {"status": "pass", "evidence_ref": ""}})
    assert blocked is True and reasons
    blocked, reasons = practice.gate_blocks_release({})
    assert blocked is True and reasons


def test_should_rollback_first_assertions():
    base = {"impact_expanding": False, "rollbackable_change": False, "clue_narrowing": True}
    assert _skip_if_not_implemented(lambda: practice.should_rollback_first(base)) is False
    assert practice.should_rollback_first({**base, "impact_expanding": True}) is True
    assert practice.should_rollback_first({**base, "rollbackable_change": True}) is True
    assert practice.should_rollback_first({**base, "clue_narrowing": False}) is False
    with pytest.raises(ValueError):
        practice.should_rollback_first({"impact_expanding": True})
    with pytest.raises(ValueError):
        practice.should_rollback_first({**base, "clue_narrowing": "yes"})
