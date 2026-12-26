"""A15 软件测试：编排演练（只读调用公共模块 monitoring-mlops）、缺陷副本与 service-review 9 项检查。

所有夹具均为**测试夹具，不是数据集；不用于业务读数/不作为案例数据引用**；
SLO、阈值、窗口、分桶是示例参数，不是 SLO 承诺、不是实测、不是平台事故/读数。
不联网、不调用 APM/日志/追踪/告警/MLOps 平台、不使用 GPU。
练习断言只在 tests/test_practice.py，避免 skip 计数重复。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

BASE = Path(__file__).resolve().parents[1]
COMMON = BASE.parents[1] / "common" / "monitoring-mlops"
if str(BASE) not in sys.path:
    sys.path.insert(0, str(BASE))

import observability_review  # noqa: E402


def test_review_default_run_shows_fail_and_skip_exit_1():
    """默认夹具里 alerts 有一条 firing、drift 缺标签 skip：整体 fail，退 1（跳过不算通过）。"""
    result = observability_review.run_review()
    assert result["status"] == "fail"
    assert observability_review.exit_code_for(result["status"]) == 1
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


def test_review_clean_subset_is_ok_exit_0():
    result = observability_review.run_review(["trace", "metrics", "gate", "incident"])
    assert result["status"] == "ok"
    assert observability_review.exit_code_for(result["status"]) == 0
    assert result["summary"]["ok"] == 4


def test_defects_fail_and_skip_exit_1(tmp_path: Path):
    copied = observability_review.prepare_defects(tmp_path)
    for key in ("logs", "metrics", "rules", "observations", "baseline", "current", "bundle", "incident"):
        assert Path(copied[key]).exists()
    result = observability_review.run_review(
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
    assert "required_fields" in by_stage["trace"]["failed"]
    assert by_stage["metrics"]["status"] == "fail"
    assert "window_gaps" in by_stage["metrics"]["failed"]
    assert by_stage["drift"]["status"] == "fail"
    assert by_stage["drift"]["review_required"] is True
    assert by_stage["gate"]["status"] == "fail"
    assert by_stage["gate"]["gate_passed"] is False
    assert by_stage["incident"]["status"] == "fail"
    assert result["status"] == "fail"
    assert observability_review.exit_code_for(result["status"]) == 1


def test_defects_copies_do_not_touch_source(tmp_path: Path):
    source = COMMON / "fixtures" / "fixture_logs_broken.jsonl"
    before = source.read_text(encoding="utf-8")
    copied = observability_review.prepare_defects(tmp_path)
    logs_path = Path(copied["logs"])
    logs_path.write_text(logs_path.read_text(encoding="utf-8"), encoding="utf-8")
    assert source.read_text(encoding="utf-8") == before


def test_review_missing_input_is_error_exit_2():
    result = observability_review.run_review(["trace"], {"logs": str(BASE / "out" / "does_not_exist.jsonl")})
    assert result["status"] == "error"
    assert observability_review.exit_code_for(result["status"]) == 2
    assert result["stages"][0]["returncode"] == 2


def test_review_unknown_stage_raises():
    with pytest.raises(ValueError):
        observability_review.run_review(["not_a_stage"])


def test_review_relative_path_resolves_from_caller_cwd():
    rel = "../../common/monitoring-mlops/fixtures/fixture_logs_broken.jsonl"
    result = observability_review.run_review(["trace"], {"logs": rel}, cwd=BASE)
    assert result["status"] == "fail"
    assert result["stages"][0]["returncode"] == 1


def test_overall_status_rules():
    assert observability_review.overall_status([{"status": "ok", "returncode": 0}]) == "ok"
    assert (
        observability_review.overall_status(
            [{"status": "ok", "returncode": 0}, {"status": "ok_with_skip", "returncode": 1}]
        )
        == "ok_with_skip"
    )
    assert observability_review.overall_status([{"status": "skip", "returncode": 1}]) == "skip"
    assert (
        observability_review.overall_status([{"status": "fail", "returncode": 1}, {"status": "ok", "returncode": 0}])
        == "fail"
    )
    assert (
        observability_review.overall_status([{"status": "error", "returncode": 2}, {"status": "fail", "returncode": 1}])
        == "error"
    )
    assert observability_review.exit_code_for("ok") == 0
    assert observability_review.exit_code_for("ok_with_skip") == 1
    assert observability_review.exit_code_for("skip") == 1
    assert observability_review.exit_code_for("fail") == 1
    assert observability_review.exit_code_for("error") == 2


def test_service_review_nine_checks_and_summary(tmp_path: Path):
    copied = observability_review.prepare_service_review(tmp_path)
    assert len(copied) == 10
    result = observability_review.run_service_review(copied)
    checks = {item["check_id"]: item for item in result["checks"]}
    assert set(checks) == {
        "trace_ok",
        "trace_broken",
        "metrics_ok",
        "metrics_gappy",
        "alerts_default",
        "incident_ok",
        "incident_bad",
        "gate_ok",
        "gate_bad",
    }
    assert len(checks) == 9
    assert checks["trace_ok"]["status"] == "ok"
    assert checks["trace_broken"]["status"] == "fail"
    assert checks["metrics_ok"]["status"] == "ok"
    assert checks["metrics_gappy"]["status"] == "fail"
    assert checks["alerts_default"]["status"] == "fail"
    assert checks["incident_ok"]["status"] == "ok"
    assert checks["incident_bad"]["status"] == "fail"
    assert checks["gate_ok"]["status"] == "ok"
    assert checks["gate_bad"]["status"] == "fail"
    assert result["status"] == "fail"
    assert result["summary"]["total"] == 9
    assert result["summary"]["ok"] == 4
    assert result["summary"]["fail"] == 5
    assert all(item["suggestion"] for item in result["checks"])
    assert observability_review.main(["--mode", "service-review", "--service-review-dir", str(tmp_path)]) == 1
    summary = json.loads((tmp_path / "summary.json").read_text(encoding="utf-8"))
    assert summary["mode"] == "service-review"
    assert summary["summary"]["total"] == 9


def test_service_review_keep_preserves_hand_edits(tmp_path: Path):
    copied = observability_review.prepare_service_review(tmp_path)
    broken = Path(copied["fixture_logs_broken.jsonl"])
    lines = [line for line in broken.read_text(encoding="utf-8").splitlines() if line.strip()]
    broken.write_text("\n".join(lines[:2]) + "\n", encoding="utf-8")
    reused = observability_review.prepare_service_review(tmp_path, keep=True)
    assert Path(reused["fixture_logs_broken.jsonl"]).read_text(encoding="utf-8").count("\n") == 2
    result = observability_review.run_service_review(reused)
    checks = {item["check_id"]: item for item in result["checks"]}
    assert checks["trace_broken"]["status"] == "ok"


def test_service_review_keep_missing_copies_raises(tmp_path: Path):
    with pytest.raises(FileNotFoundError):
        observability_review.prepare_service_review(tmp_path, keep=True)


def test_keep_service_review_only_with_service_review(tmp_path: Path):
    assert observability_review.main(["--mode", "run", "--keep-service-review"]) == 2
    missing_dir = tmp_path / "does_not_exist_service_review"
    code = observability_review.main(
        ["--mode", "service-review", "--keep-service-review", "--service-review-dir", str(missing_dir)]
    )
    assert code == 2


def test_single_stage_rerun_after_manual_edit(tmp_path: Path):
    copied = observability_review.prepare_service_review(tmp_path)
    result = observability_review.run_review(["gate"], {"bundle": copied["fixture_mlops_bundle_ok.json"]})
    assert result["status"] == "ok"
    assert result["stages"][0]["gate_passed"] is True


def test_thin_wrapper_does_not_call_a12_or_b13():
    source = (BASE / "observability_review.py").read_text(encoding="utf-8")
    assert "common/evaluation" not in source
    assert "common\\evaluation" not in source
    assert "deploy_pipeline" not in source
    assert "mlops_review" not in source
    assert "monitoring_drill" not in source
