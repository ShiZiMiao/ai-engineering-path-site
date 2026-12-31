"""pytest 用例：软件测试（夹具为手写构造，不是数据集）。

覆盖：trace 日志校验/Trace 树还原/关键路径/首错 Span/断链缺陷、metrics 窗口聚合/分位/缺口、
alerts SLO 错误预算/告警状态/恢复/静默/去重/跳过、drift PSI/缺失率/未见过类别/小样本/延迟标签、
gate 数据卡/模型卡/评测门/回归门/复现清单/版本一致、incident 时间线与行动项、CLI 退出码与缺输入、
夹具声明与模块命名约定。
"""

from __future__ import annotations

import ast
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

BASE = Path(__file__).resolve().parents[1]
FIXTURES = BASE / "fixtures"
sys.path.insert(0, str(BASE))

from alerts import run_alerts  # noqa: E402
from common import CheckError, exit_code_for, load_contract  # noqa: E402
from drift import run_drift  # noqa: E402
from incident_review import run_incident  # noqa: E402
from metrics import run_metrics  # noqa: E402
from mlops_gate import run_gate  # noqa: E402
from trace_logs import run_trace  # noqa: E402

CONTRACT = load_contract(FIXTURES / "contract.json")
STDLIB_NAMES = set(sys.stdlib_module_names)


def _cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(BASE / "main.py"), *args],
        cwd=str(BASE),
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def _write_json(tmp_path: Path, name: str, data: dict) -> Path:
    path = tmp_path / name
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return path


def _write_text(tmp_path: Path, name: str, text: str) -> Path:
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return path


# ---- trace ----


def test_trace_ok_fixture_has_two_traces_and_tool_error():
    result = run_trace(str(FIXTURES / "fixture_logs_ok.jsonl"), CONTRACT)
    assert result["status"] == "ok"
    assert exit_code_for(result) == 0
    assert result["trace_count"] == 2
    assert result["error_trace_count"] == 1
    first, second = result["traces"]
    assert first["trace_id"] == "MX-tr-001"
    assert first["status"] == "ok"
    assert first["root_ms"] == 900.0
    assert first["tokens"] == 1200
    assert first["first_error_span"] is None
    assert first["tool_calls"][0]["tool_name"] == "lookup_order"
    assert first["tool_calls"][0]["status"] == "ok"
    # 第二根 trace：工具先超时再重试成功，但根 Span 仍为 error，首个错误 Span 指向超时的工具 Span。
    assert second["trace_id"] == "MX-tr-002"
    assert second["status"] == "error"
    assert second["tokens"] == 900
    assert second["first_error_span"]["span_id"] == "MX-s2-05"
    assert second["first_error_span"]["status"] == "timeout"
    assert second["first_error_span"]["error_code"] == "TOOL_TIMEOUT"
    assert [call["status"] for call in second["tool_calls"]] == ["timeout", "ok"]
    assert result["note"] == "测试夹具，不是数据集；不用于业务读数/不作为案例数据引用"


def test_trace_critical_path_and_self_time():
    result = run_trace(str(FIXTURES / "fixture_logs_ok.jsonl"), CONTRACT)
    first = result["traces"][0]
    # 根 900ms，串行子链 gateway(20) + agent(20) + llm(380) + tool(170) + 其他自耗时，关键路径等于根耗时。
    assert first["critical_path_ms"] == 900.0
    assert first["uncovered_wait_ms"] == 0.0
    spans = {span["span_id"]: span for span in first["spans"]}
    assert spans["MX-s1-02"]["self_ms"] >= 0
    assert spans["MX-s1-00"]["parent_span_id"] is None
    second = result["traces"][1]
    spans2 = {span["span_id"]: span for span in second["spans"]}
    assert spans2["MX-s2-05"]["self_ms"] == 200.0
    assert spans2["MX-s2-06"]["self_ms"] == 150.0


def test_trace_broken_fixture_fails_without_reconstruction():
    result = run_trace(str(FIXTURES / "fixture_logs_broken.jsonl"), CONTRACT)
    assert result["status"] == "fail"
    assert exit_code_for(result) == 1
    failed = set(result["failed"])
    assert "required_fields" in failed
    assert "allowed_values" in failed
    assert "durations" in failed
    assert "parent_links" in failed
    assert "reconstruct" in result["skipped"]
    assert result["traces"] == []
    reasons = {item["id"]: item for item in result["checks"]}
    assert "span_name" in reasons["required_fields"]["detail"]
    assert "孤立 Span" in reasons["parent_links"]["detail"]
    assert any(item["status"] == "skip" and item.get("reason") for item in result["checks"])


def test_trace_empty_log_is_skip_not_ok(tmp_path: Path):
    empty = _write_text(tmp_path, "empty.jsonl", "\n")
    result = run_trace(str(empty), CONTRACT)
    assert result["status"] == "skip"
    assert exit_code_for(result) == 1
    assert result["checks"][0]["reason"]


def test_trace_clock_skew_child_outside_parent(tmp_path: Path):
    lines = [
        {
            "ts": "2026-01-15T10:00:00.000Z",
            "level": "INFO",
            "service": "MX-api",
            "trace_id": "MX-tr-skew",
            "request_id": "MX-req-skew",
            "span_id": "MX-a",
            "parent_span_id": None,
            "span_name": "root",
            "start_ts": "2026-01-15T10:00:00.000Z",
            "end_ts": "2026-01-15T10:00:00.500Z",
            "status": "ok",
        },
        {
            "ts": "2026-01-15T10:00:00.600Z",
            "level": "INFO",
            "service": "MX-api",
            "trace_id": "MX-tr-skew",
            "request_id": "MX-req-skew",
            "span_id": "MX-b",
            "parent_span_id": "MX-a",
            "span_name": "child",
            "start_ts": "2026-01-15T10:00:00.600Z",
            "end_ts": "2026-01-15T10:00:00.700Z",
            "status": "ok",
        },
    ]
    path = _write_text(tmp_path, "skew.jsonl", "\n".join(json.dumps(line) for line in lines) + "\n")
    result = run_trace(str(path), CONTRACT)
    assert result["status"] == "fail"
    assert "parent_child_time_order" in result["failed"]


def test_trace_contract_missing_section_raises():
    with pytest.raises(CheckError):
        run_trace(str(FIXTURES / "fixture_logs_ok.jsonl"), {})


# ---- metrics ----


def test_metrics_ok_fixture_aggregates_two_windows():
    result = run_metrics(str(FIXTURES / "fixture_metrics.csv"), CONTRACT)
    assert result["status"] == "ok"
    assert exit_code_for(result) == 0
    assert result["window_count"] == 2
    assert result["gaps"] == []
    first, second = result["windows"]
    assert first["derived"]["request_total"] == 20.0
    assert first["derived"]["error_rate"] == 0.05
    assert first["derived"]["timeout_rate"] == 0.0
    # nearest_rank: 20 个值中 p50 是第 10 个=290，p95 是第 19 个=380
    latencies = first["metrics"]["latency_ms"]["percentiles"]
    assert latencies == {"p50": 290.0, "p95": 380.0}
    second_lat = second["metrics"]["latency_ms"]["percentiles"]
    assert second_lat["p50"] == 290.0
    assert second_lat["p95"] == 1500.0
    assert second["derived"]["timeout_rate"] == 0.05


def test_metrics_gappy_fixture_fails_on_gap():
    result = run_metrics(str(FIXTURES / "fixture_metrics_gappy.csv"), CONTRACT)
    assert result["status"] == "fail"
    assert "window_gaps" in result["failed"]
    assert len(result["gaps"]) == 1
    assert "窗口缺口" in result["gaps"][0]["reason"]


def test_metrics_missing_columns_fails(tmp_path: Path):
    path = _write_text(tmp_path, "bad.csv", "ts,service,value\n2026-01-15T10:00:01Z,MX-api,1\n")
    result = run_metrics(str(path), CONTRACT)
    assert result["status"] == "fail"
    assert "required_columns" in result["failed"]
    assert "params" in result["skipped"]


def test_metrics_missing_params_is_exit_2(tmp_path: Path):
    path = _write_text(
        tmp_path,
        "noparams.csv",
        "ts,service,metric,value\n2026-01-15T10:00:01Z,MX-api,requests_total,1\n",
    )
    with pytest.raises(CheckError):
        run_metrics(str(path), CONTRACT)


def test_metrics_params_override_changes_window(tmp_path: Path):
    params = _write_json(
        tmp_path,
        "params.json",
        {"window_seconds": 120, "percentiles": [50], "bucket_origin": "2026-01-15T10:00:00Z"},
    )
    result = run_metrics(str(FIXTURES / "fixture_metrics.csv"), CONTRACT, str(params))
    assert result["params_source"] == str(params)
    assert result["window_count"] == 1
    assert result["window_seconds"] == 120
    assert list(result["windows"][0]["metrics"]["latency_ms"]["percentiles"]) == ["p50"]


def test_metrics_invalid_window_is_exit_2(tmp_path: Path):
    params = _write_json(
        tmp_path,
        "bad_params.json",
        {"window_seconds": 0, "percentiles": [95], "bucket_origin": "2026-01-15T10:00:00Z"},
    )
    with pytest.raises(CheckError):
        run_metrics(str(FIXTURES / "fixture_metrics.csv"), CONTRACT, str(params))


# ---- alerts ----


def test_alerts_ok_fixture_states_budget_and_dedup():
    result = run_alerts(
        str(FIXTURES / "fixture_slo_alert_rules.json"),
        str(FIXTURES / "fixture_alert_observations.json"),
        CONTRACT,
    )
    # 一条规则 firing、一条 silenced 的重复规则 firing，其余 pass/skip，整体不是 ok。
    assert result["status"] == "fail"
    assert exit_code_for(result) == 1
    rules = {rule["rule_id"]: rule for rule in result["rules"]}
    assert rules["MX-rule-error-rate"]["state"] == "firing"
    assert rules["MX-rule-error-rate"]["transitions"][0]["to"] == "pending"
    assert rules["MX-rule-error-rate"]["transitions"][1]["to"] == "firing"
    assert rules["MX-rule-error-rate"]["notification"] == "notify"
    assert rules["MX-rule-p95-latency"]["state"] == "ok"
    assert rules["MX-rule-error-rate-duplicate"]["silenced"] is True
    assert rules["MX-rule-error-rate-duplicate"]["notification"] == "suppressed_by_silence"
    # 去重后其余活跃规则为 suppressed_by_dedup；首条保留 notify
    assert rules["MX-rule-error-rate"]["notification"] == "notify"
    assert rules["MX-rule-tool-timeout"]["state"] == "skip"
    assert "窗口不足" in rules["MX-rule-tool-timeout"]["reason"]
    dedup = result["deduplicated"]
    assert dedup and dedup[0]["dedup_key"] == "api-health"
    assert "MX-rule-error-rate" in dedup[0]["rule_ids"]
    slos = {slo["slo_id"]: slo for slo in result["slos"]}
    avail = slos["MX-slo-api-availability"]
    assert avail["allowed_bad_rate"] == 0.01
    assert avail["bad_rate"] == 0.004
    assert avail["error_budget_consumed"] == 0.4
    assert avail["error_budget_remaining"] == 0.6
    latency = slos["MX-slo-api-latency"]
    assert latency["bad_rate"] == 0.012
    assert latency["error_budget_consumed"] == 0.24
    assert latency["error_budget_remaining"] == 0.76


def test_alerts_resolved_after_recovery(tmp_path: Path):
    rules = {
        "slos": [{"slo_id": "MX-slo-1", "sli": "error_rate", "target": 0.99, "window_s": 60}],
        "rules": [
            {
                "rule_id": "MX-rule-1",
                "slo_id": "MX-slo-1",
                "indicator": "error_rate",
                "comparator": ">",
                "threshold": 0.02,
                "window_s": 60,
                "for_s": 60,
                "severity": "sev2",
                "recovery_condition": {"comparator": "<", "threshold": 0.01, "for_s": 60},
                "runbook_ref": "runbook:MX-rule-1",
            }
        ],
    }
    observations = {
        "observations": [
            {"ts": "2026-01-15T10:00:00Z", "rule_id": "MX-rule-1", "value": 0.01},
            {"ts": "2026-01-15T10:00:30Z", "rule_id": "MX-rule-1", "value": 0.03},
            {"ts": "2026-01-15T10:01:00Z", "rule_id": "MX-rule-1", "value": 0.04},
            {"ts": "2026-01-15T10:01:30Z", "rule_id": "MX-rule-1", "value": 0.05},
            {"ts": "2026-01-15T10:02:00Z", "rule_id": "MX-rule-1", "value": 0.008},
            {"ts": "2026-01-15T10:02:30Z", "rule_id": "MX-rule-1", "value": 0.007},
            {"ts": "2026-01-15T10:03:00Z", "rule_id": "MX-rule-1", "value": 0.006},
        ],
        "slo_observations": [{"slo_id": "MX-slo-1", "total": 100, "bad": 0}],
    }
    rules_path = _write_json(tmp_path, "rules.json", rules)
    obs_path = _write_json(tmp_path, "obs.json", observations)
    result = run_alerts(str(rules_path), str(obs_path), CONTRACT)
    assert result["status"] == "ok"
    state = result["rules"][0]["state"]
    assert state == "resolved"
    assert result["rules"][0]["notification"] == "notify"


def test_alerts_budget_exhausted_fails(tmp_path: Path):
    rules_path = FIXTURES / "fixture_slo_alert_rules.json"
    observations = json.loads((FIXTURES / "fixture_alert_observations.json").read_text(encoding="utf-8"))
    for item in observations["slo_observations"]:
        if item["slo_id"] == "MX-slo-api-availability":
            item["bad"] = 30
    obs_path = _write_json(tmp_path, "obs.json", observations)
    result = run_alerts(str(rules_path), str(obs_path), CONTRACT)
    avail = {slo["slo_id"]: slo for slo in result["slos"]}["MX-slo-api-availability"]
    assert avail["budget_exhausted"] is True
    assert avail["error_budget_remaining"] < 0
    assert "slo:MX-slo-api-availability" in result["failed"]


def test_alerts_missing_rule_field_is_exit_2(tmp_path: Path):
    rules = json.loads((FIXTURES / "fixture_slo_alert_rules.json").read_text(encoding="utf-8"))
    del rules["rules"][0]["runbook_ref"]
    rules_path = _write_json(tmp_path, "rules.json", rules)
    with pytest.raises(CheckError):
        run_alerts(str(rules_path), str(FIXTURES / "fixture_alert_observations.json"), CONTRACT)


def test_alerts_missing_window_s_is_exit_2(tmp_path: Path):
    rules = json.loads((FIXTURES / "fixture_slo_alert_rules.json").read_text(encoding="utf-8"))
    del rules["rules"][0]["window_s"]
    rules_path = _write_json(tmp_path, "rules.json", rules)
    with pytest.raises(CheckError):
        run_alerts(str(rules_path), str(FIXTURES / "fixture_alert_observations.json"), CONTRACT)


def test_alerts_rule_without_observations_is_skip(tmp_path: Path):
    rules = json.loads((FIXTURES / "fixture_slo_alert_rules.json").read_text(encoding="utf-8"))
    rules["rules"] = [rules["rules"][0]]
    rules_path = _write_json(tmp_path, "rules.json", rules)
    obs_path = _write_json(
        tmp_path,
        "obs.json",
        {"observations": [], "slo_observations": [{"slo_id": "MX-slo-api-availability", "total": 10, "bad": 0}]},
    )
    result = run_alerts(str(rules_path), str(obs_path), CONTRACT)
    assert result["status"] == "ok_with_skip"
    assert result["rules"][0]["reason"]


# ---- drift ----


def test_drift_ok_fixture_has_no_review_triggered():
    result = run_drift(
        str(FIXTURES / "fixture_drift_baseline.csv"),
        str(FIXTURES / "fixture_drift_current_ok.csv"),
        CONTRACT,
    )
    assert result["review_required"] is False
    assert "features" in result
    assert result["features"][0]["feature"] == "amount"
    assert result["features"][0]["status"] == "pass"
    assert result["features"][1]["status"] == "pass"
    # 未传 --labels：label_quality 必须 skip 写原因，跳过不算通过。
    assert result["label_quality"]["status"] == "skip"
    assert result["label_quality"]["reason"]
    assert result["status"] == "ok_with_skip"
    assert exit_code_for(result) == 1


def test_drift_shift_fixture_triggers_review():
    result = run_drift(
        str(FIXTURES / "fixture_drift_baseline.csv"),
        str(FIXTURES / "fixture_drift_current_shift.csv"),
        CONTRACT,
    )
    assert result["status"] == "fail"
    assert result["review_required"] is True
    amount, channel = result["features"]
    assert amount["psi"] > amount["psi_threshold"]
    assert amount["null_rate_delta"] > 0.05
    assert channel["unseen_category_rate"] > 0.1
    assert "review_required" in amount["reason"]


def test_drift_small_sample_is_skip_not_pass():
    result = run_drift(
        str(FIXTURES / "fixture_drift_baseline.csv"),
        str(FIXTURES / "fixture_drift_small_sample.csv"),
        CONTRACT,
    )
    assert result["status"] == "ok_with_skip"
    assert exit_code_for(result) == 1
    assert result["review_required"] is False
    assert all(feature["status"] == "skip" for feature in result["features"])
    skipped = {item["id"]: item for item in result["checks"] if item["status"] == "skip"}
    assert "min_samples" in skipped
    assert "min_samples" in skipped["min_samples"]["reason"]


def test_drift_labels_delayed_makes_label_quality_skip():
    result = run_drift(
        str(FIXTURES / "fixture_drift_baseline.csv"),
        str(FIXTURES / "fixture_drift_current_ok.csv"),
        CONTRACT,
        labels_path=str(FIXTURES / "fixture_quality_labels_delayed.json"),
    )
    label_quality = result["label_quality"]
    assert label_quality["status"] == "skip"
    assert label_quality["coverage"] == 0.7
    assert label_quality["coverage"] < label_quality["min_label_coverage"]
    assert label_quality["quality_conclusion"] is None
    assert "延迟" in label_quality["reason"]


def test_drift_missing_columns_fails(tmp_path: Path):
    current = _write_text(tmp_path, "cur.csv", "record_id,amount\nMX-1,10\n")
    result = run_drift(str(FIXTURES / "fixture_drift_baseline.csv"), str(current), CONTRACT)
    assert result["status"] == "fail"
    assert "feature_columns" in result["failed"]


def test_drift_missing_params_is_exit_2(tmp_path: Path):
    baseline = _write_text(tmp_path, "base.csv", "record_id,amount,channel\nMX-1,10,app\n")
    with pytest.raises(CheckError):
        run_drift(str(baseline), str(FIXTURES / "fixture_drift_current_ok.csv"), CONTRACT)


def test_drift_bad_bin_rule_is_exit_2(tmp_path: Path):
    baseline = (FIXTURES / "fixture_drift_baseline.csv").read_text(encoding="utf-8")
    baseline = baseline.replace('"edges": [0, 50, 100, 200, 1000]', '"edges": [100, 50]')
    path = _write_text(tmp_path, "base.csv", baseline)
    with pytest.raises(CheckError):
        run_drift(str(path), str(FIXTURES / "fixture_drift_current_ok.csv"), CONTRACT)


# ---- gate ----


def test_gate_ok_bundle_passes():
    result = run_gate(str(FIXTURES / "fixture_mlops_bundle_ok.json"), CONTRACT)
    assert result["status"] == "ok"
    assert exit_code_for(result) == 0
    assert result["gate_passed"] is True
    assert result["failed"] == []
    passed_ids = {item["id"] for item in result["checks"] if item["status"] == "pass"}
    assert "status:regression_gate" in passed_ids
    assert "version_consistency" in passed_ids


def test_gate_bad_bundle_fails_with_reasons():
    result = run_gate(str(FIXTURES / "fixture_mlops_bundle_bad.json"), CONTRACT)
    assert result["status"] == "fail"
    assert result["gate_passed"] is False
    failed = set(result["failed"])
    assert "section:data_card" in failed
    assert "status:regression_gate" in failed
    assert "version_consistency" in failed
    assert "optional:notes" in result["skipped"]
    reasons = {item["id"]: item for item in result["checks"]}
    assert "schema_version" in reasons["section:data_card"]["detail"]
    assert "skip" in reasons["status:regression_gate"]["detail"]
    assert "version_linkage:command" in failed
    assert "version_linkage:code_commit" in failed
    # 缺陷包中 repro_manifest.data_version 与 version.data_version 不一致，链路校验应报出
    assert "repro_manifest_linkage" in failed


def test_gate_regression_gate_missing_is_blocking():
    bundle = json.loads((FIXTURES / "fixture_mlops_bundle_ok.json").read_text(encoding="utf-8"))
    bundle["regression_gate"]["status"] = "missing"
    with TemporaryDirectory() as td:
        path = Path(td) / "bundle.json"
        path.write_text(json.dumps(bundle), encoding="utf-8")
        result = run_gate(str(path), CONTRACT)
    assert result["status"] == "fail"
    assert "status:regression_gate" in result["failed"]


def test_gate_missing_section_is_fail(tmp_path: Path):
    bundle = json.loads((FIXTURES / "fixture_mlops_bundle_ok.json").read_text(encoding="utf-8"))
    del bundle["model_card"]
    path = _write_json(tmp_path, "bundle.json", bundle)
    result = run_gate(str(path), CONTRACT)
    assert "section:model_card" in result["failed"]


def test_gate_missing_contract_section_is_exit_2():
    contract = json.loads(json.dumps(CONTRACT))
    del contract["gate"]
    with pytest.raises(CheckError):
        run_gate(str(FIXTURES / "fixture_mlops_bundle_ok.json"), contract)


# ---- incident ----


def test_incident_ok_passes():
    result = run_incident(str(FIXTURES / "fixture_incident_ok.json"), CONTRACT)
    assert result["status"] == "ok"
    assert exit_code_for(result) == 0
    assert result["completeness"] == 1.0
    assert result["failed"] == []


def test_incident_bad_fails_on_timeline_evidence_actions():
    result = run_incident(str(FIXTURES / "fixture_incident_bad.json"), CONTRACT)
    assert result["status"] == "fail"
    failed = set(result["failed"])
    assert "severity" in failed
    assert "timeline" in failed
    assert "root_cause" in failed
    assert "mitigation" in failed
    assert "action_items" in failed
    assert "lessons" in result["skipped"]


def test_incident_missing_fields_block_downstream(tmp_path: Path):
    incident = json.loads((FIXTURES / "fixture_incident_ok.json").read_text(encoding="utf-8"))
    del incident["rollback"]
    path = _write_json(tmp_path, "incident.json", incident)
    result = run_incident(str(path), CONTRACT)
    assert result["status"] == "fail"
    assert "required_fields" in result["failed"]
    assert result["completeness"] == 0.0


def test_incident_evidence_ref_not_registered_fails(tmp_path: Path):
    incident = json.loads((FIXTURES / "fixture_incident_ok.json").read_text(encoding="utf-8"))
    incident["root_cause"]["evidence_ids"] = ["MX-ev-unknown"]
    path = _write_json(tmp_path, "incident.json", incident)
    result = run_incident(str(path), CONTRACT)
    assert result["status"] == "fail"
    assert "root_cause" in result["failed"]


# ---- CLI ----


def test_cli_help_lists_six_subcommands():
    proc = _cli("--help")
    assert proc.returncode == 0
    for name in ("trace", "metrics", "alerts", "drift", "gate", "incident"):
        assert name in proc.stdout


def test_cli_exit_codes(tmp_path: Path):
    ok = _cli("trace", "--logs", "fixtures/fixture_logs_ok.jsonl")
    assert ok.returncode == 0
    bad = _cli("incident", "--incident", "fixtures/fixture_incident_bad.json")
    assert bad.returncode == 1
    missing = _cli("trace", "--logs", str(tmp_path / "missing.jsonl"))
    assert missing.returncode == 2
    assert "error:" in missing.stderr


def test_cli_out_file_written(tmp_path: Path):
    out = tmp_path / "nested" / "gate.json"
    proc = _cli("gate", "--bundle", "fixtures/fixture_mlops_bundle_ok.json", "--out", str(out))
    assert proc.returncode == 0
    written = json.loads(out.read_text(encoding="utf-8"))
    assert written["status"] == "ok"


# ---- 夹具声明与模块命名 ----


def test_fixtures_have_notice_declaration():
    json_files = sorted(FIXTURES.glob("*.json"))
    assert json_files
    for path in json_files:
        data = json.loads(path.read_text(encoding="utf-8"))
        assert data.get("_notice") == "测试夹具，不是数据集；不用于业务读数/不作为案例数据引用", path.name
        assert "示例参数" in data.get("_example_notice", "") or path.name == "contract.json", path.name
    for path in sorted(FIXTURES.glob("*.csv")):
        text = path.read_text(encoding="utf-8")
        assert "测试夹具，不是数据集" in text, path.name
        assert "示例参数" in text, path.name
    for path in sorted(FIXTURES.glob("*.jsonl")):
        text = path.read_text(encoding="utf-8")
        assert "fixture" in path.name
        assert "MX-" in text


def test_module_names_do_not_shadow_stdlib():
    for path in BASE.glob("*.py"):
        assert path.stem not in STDLIB_NAMES, f"{path.name} 与标准库同名"


def test_no_network_imports_in_source():
    forbidden = {"socket", "urllib", "http", "requests", "httpx", "aiohttp"}
    for path in [*BASE.glob("*.py"), *sorted((BASE / "tests").glob("*.py"))]:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names = [alias.name.split(".")[0] for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                names = [node.module.split(".")[0]]
            else:
                continue
            assert not (set(names) & forbidden), f"{path.name} 导入了网络模块 {names}"
