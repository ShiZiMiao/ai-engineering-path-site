"""B13 软件测试：编排演练（只读调用公共模块 monitoring-mlops）、缺陷副本、B 侧 model-review 与练习断言。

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

import mlops_review  # noqa: E402
import practice  # noqa: E402


def _skip_if_not_implemented(fn):
    try:
        return fn()
    except NotImplementedError as exc:
        pytest.skip(str(exc))


def test_review_default_run_shows_fail_and_skip_exit_1():
    """默认夹具里 alerts 有一条 firing、drift 缺标签 skip：整体 fail，退 1。"""
    result = mlops_review.run_review()
    assert result["status"] == "fail"
    assert mlops_review.exit_code_for(result["status"]) == 1
    assert result["summary"]["total"] == 6
    by_stage = {item["stage"]: item for item in result["stages"]}
    assert by_stage["trace"]["status"] == "ok"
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


def test_review_clean_subset_is_ok_exit_0():
    result = mlops_review.run_review(["trace", "metrics", "gate", "incident"])
    assert result["status"] == "ok"
    assert mlops_review.exit_code_for(result["status"]) == 0
    assert result["summary"]["ok"] == 4


def test_defects_fail_and_skip_exit_1(tmp_path: Path):
    copied = mlops_review.prepare_defects(tmp_path)
    for key in ("logs", "metrics", "rules", "observations", "baseline", "current", "bundle", "incident"):
        assert Path(copied[key]).exists()
    result = mlops_review.run_review(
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
    assert mlops_review.exit_code_for(result["status"]) == 1


def test_defects_copy_change_does_not_touch_source(tmp_path: Path):
    source = COMMON / "fixtures" / "fixture_logs_broken.jsonl"
    before = source.read_text(encoding="utf-8")
    copied = mlops_review.prepare_defects(tmp_path)
    logs_path = Path(copied["logs"])
    logs_path.write_text(logs_path.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    assert source.read_text(encoding="utf-8") == before
    assert logs_path.read_text(encoding="utf-8") != before


def test_review_missing_input_is_error_exit_2():
    result = mlops_review.run_review(["trace"], {"logs": str(BASE / "out" / "does_not_exist.jsonl")})
    assert result["status"] == "error"
    assert mlops_review.exit_code_for(result["status"]) == 2
    assert result["stages"][0]["returncode"] == 2


def test_review_unknown_stage_raises():
    with pytest.raises(ValueError):
        mlops_review.run_review(["not_a_stage"])


def test_review_relative_path_resolves_from_caller_cwd():
    rel = "../../common/monitoring-mlops/fixtures/fixture_logs_broken.jsonl"
    result = mlops_review.run_review(["trace"], {"logs": rel}, cwd=BASE)
    assert result["status"] == "fail"
    assert result["stages"][0]["returncode"] == 1


def test_overall_status_rules():
    assert mlops_review.overall_status([{"status": "ok", "returncode": 0}]) == "ok"
    assert (
        mlops_review.overall_status([{"status": "ok", "returncode": 0}, {"status": "ok_with_skip", "returncode": 1}])
        == "ok_with_skip"
    )
    assert mlops_review.overall_status([{"status": "skip", "returncode": 1}]) == "skip"
    assert (
        mlops_review.overall_status([{"status": "fail", "returncode": 1}, {"status": "ok", "returncode": 0}]) == "fail"
    )
    assert (
        mlops_review.overall_status([{"status": "error", "returncode": 2}, {"status": "fail", "returncode": 1}])
        == "error"
    )
    assert mlops_review.exit_code_for("ok") == 0
    assert mlops_review.exit_code_for("ok_with_skip") == 1
    assert mlops_review.exit_code_for("skip") == 1
    assert mlops_review.exit_code_for("fail") == 1
    assert mlops_review.exit_code_for("error") == 2


def test_model_review_checks_and_suggestions(tmp_path: Path):
    result = mlops_review.run_model_review(mlops_review.prepare_model_review(tmp_path))
    by_check = {item["check_id"]: item for item in result["checks"]}
    assert result["status"] == "fail"
    assert result["summary"]["total"] == 8
    assert by_check["drift_ok"]["status"] == "ok_with_skip"
    assert by_check["drift_ok"]["label_quality_status"] == "skip"
    assert by_check["drift_shift"]["status"] == "fail"
    assert by_check["drift_shift"]["review_required"] is True
    assert "review" in by_check["drift_shift"]["suggestion"]
    assert by_check["drift_small"]["status"] == "ok_with_skip"
    assert by_check["drift_small"]["returncode"] == 1
    assert by_check["drift_delayed"]["status"] == "ok_with_skip"
    assert by_check["gate_ok"]["status"] == "ok"
    assert by_check["gate_bad"]["status"] == "fail"
    assert by_check["incident_ok"]["status"] == "ok"
    assert by_check["incident_bad"]["status"] == "fail"


def test_model_review_keep_requires_existing_copies(tmp_path: Path):
    with pytest.raises(FileNotFoundError):
        mlops_review.prepare_model_review(tmp_path, keep=True)


def test_model_review_keep_preserves_manual_edits(tmp_path: Path):
    copied = mlops_review.prepare_model_review(tmp_path)
    bundle = Path(copied["fixture_mlops_bundle_ok.json"])
    bundle.write_text(bundle.read_text(encoding="utf-8").replace('"pass"', '"skip"', 1), encoding="utf-8")
    mlops_review.prepare_model_review(tmp_path, keep=True)
    assert '"skip"' in bundle.read_text(encoding="utf-8")


def test_keep_model_review_requires_model_review_mode():
    assert mlops_review.main(["--mode", "run", "--keep-model-review", "--out", str(BASE / "out" / "x.json")]) == 2


def test_triage_b_symptom_assertions():
    assert _skip_if_not_implemented(lambda: practice.triage_b_symptom("feature_null_spike")) == (
        "data_quality_and_upstream"
    )
    assert practice.triage_b_symptom("score_distribution_shift") == "drift_and_review"
    assert practice.triage_b_symptom("labels_not_arrived") == "delayed_labels_proxy_metric"
    assert practice.triage_b_symptom("gate_version_mismatch") == "version_pointers_and_gate"
    assert practice.triage_b_symptom("rollback_still_alerting") == "version_and_config"
    with pytest.raises(ValueError):
        practice.triage_b_symptom("unknown")


def test_drift_review_action_assertions():
    _skip_if_not_implemented(lambda: practice.drift_review_action({"status": "fail"}, {"status": "ok"}))
    assert practice.drift_review_action({"status": "fail"}, {"status": "ok"}) == "review_required"
    assert practice.drift_review_action({"status": "skip"}, {"status": "ok"}) == "collect_more_samples"
    assert practice.drift_review_action({"status": "pass"}, {"status": "skip"}) == "proxy_metric_only"
    assert practice.drift_review_action({"status": "pass"}, None) == "proxy_metric_only"
    assert practice.drift_review_action({"status": "pass"}, {"status": "ok"}) == "observe"
    assert practice.drift_review_action({}, {"status": "ok"}) == "observe"


def test_version_pointers_consistent_assertions():
    import json

    bundle = json.loads((COMMON / "fixtures" / "fixture_mlops_bundle_ok.json").read_text(encoding="utf-8"))
    ok = _skip_if_not_implemented(lambda: practice.version_pointers_consistent(bundle))
    assert ok == (True, [])
    bad = json.loads((COMMON / "fixtures" / "fixture_mlops_bundle_bad.json").read_text(encoding="utf-8"))
    blocked, reasons = practice.version_pointers_consistent(bad)
    assert blocked is False and reasons
    blocked, reasons = practice.version_pointers_consistent({})
    assert blocked is False and reasons
    broken = json.loads(json.dumps(bundle))
    broken["model_card"]["model_version"] = "mx-model-9.9.9"
    blocked, reasons = practice.version_pointers_consistent(broken)
    assert blocked is False and any("model_version" in item for item in reasons)
    for field in ("seed", "command", "result_path"):
        missing = json.loads(json.dumps(bundle))
        del missing["version"][field]
        blocked, reasons = practice.version_pointers_consistent(missing)
        assert blocked is False and any(field in item for item in reasons)
    placeholder = json.loads(json.dumps(bundle))
    placeholder["version"]["command"] = "CHANGE_ME"
    blocked, reasons = practice.version_pointers_consistent(placeholder)
    assert blocked is False and any("command" in item for item in reasons)
    non_numeric_seed = json.loads(json.dumps(bundle))
    non_numeric_seed["version"]["seed"] = "seventeen"
    blocked, reasons = practice.version_pointers_consistent(non_numeric_seed)
    assert blocked is False and any("seed" in item for item in reasons)


def test_panel_gaps_assertions():
    full = {
        "feature_bins": ["amount"],
        "null_rate_and_unseen": ["channel"],
        "quantile_shift": ["amount"],
        "output_proxy_metric": "score_mean",
        "min_samples_threshold": 10,
        "threshold_source": "baseline_params",
        "trigger_action": "review",
    }
    missing = _skip_if_not_implemented(lambda: practice.panel_gaps(full))
    assert missing == []
    assert practice.panel_gaps({}) == [
        "feature_bins",
        "null_rate_and_unseen",
        "quantile_shift",
        "output_proxy_metric",
        "min_samples_threshold",
        "threshold_source",
        "trigger_action",
    ]
    partial = {key: value for key, value in full.items() if key != "threshold_source"}
    partial["trigger_action"] = ""
    assert practice.panel_gaps(partial) == ["threshold_source", "trigger_action"]
