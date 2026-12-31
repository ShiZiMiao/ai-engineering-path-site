"""报告测试：模板不能过门，正式 test 报告才能过门。"""

from __future__ import annotations

from report import check_report, write_report, write_template


def test_template_is_not_deliverable(tmp_path):
    path = tmp_path / "REPORT.md"
    write_template(path)
    problems = check_report(path)
    assert any("正式 test" in item for item in problems)


def test_generated_report_passes(tmp_path):
    path = tmp_path / "REPORT.md"
    freeze = {
        "frozen_at": "2026-12-13T00:00:00+00:00",
        "git_commit": "deadbeef",
        "model_version": "t1-hist-v1",
        "n_test": 742,
        "t1_target_mae": 22.0,
        "t1_min_mae": 23.326,
        "t2_capacity": 0.05,
        "t2_threshold": 1.096,
        "charter_sha256": "a" * 64,
        "artifact_sha256": "b" * 64,
        "test_split_sha256": "c" * 64,
    }
    test_run = {
        "run_id": "t1-test-test",
        "n_test": 742,
        "n_sold": 261,
        "model_version": "t1-hist-v1",
        "model": {"mae": 20.4, "rmse": 31.2, "p95_abs_error": 61.3, "mape": 12.4},
        "baseline": {"mae": 25.9, "rmse": 37.0, "p95_abs_error": 81.0, "mape": 17.3},
        "diff": -5.5,
        "relative": -0.213,
        "bootstrap": {"mean_diff": -5.5, "low": -7.9, "high": -3.0, "n_boot": 2000},
        "latency": {"n": 200, "p50_ms": 3.6, "p95_ms": 7.7},
        "guardrails_ok": True,
        "latency_ok": True,
        "target_mae": 22.0,
        "min_mae": 23.326,
        "decision": "达标",
        "slices": [],
        "badcases": [],
    }
    write_report(freeze, test_run, path)
    assert check_report(path) == []


def test_missing_section_detected(tmp_path):
    path = tmp_path / "REPORT.md"
    write_template(path)
    text = path.read_text(encoding="utf-8").replace("## 6. 限制与不能下的结论", "## 6. 其他")
    path.write_text(text, encoding="utf-8")
    problems = check_report(path)
    assert any("限制与不能下的结论" in item for item in problems)
