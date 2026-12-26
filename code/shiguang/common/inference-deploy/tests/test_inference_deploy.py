"""pytest 用例：软件测试（夹具为手写构造，不是数据集）。

覆盖：基线指标与尾部、成本与敏感性、容量与余量、配置契约（正常/缺陷/组合约束/跳过）、
降级阶梯（触发/恢复/回滚/质量门）、选型对照（三类场景与合规拒绝）、CLI 退出码与缺输入。
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

BASE = Path(__file__).resolve().parents[1]
FIXTURES = BASE / "fixtures"
sys.path.insert(0, str(BASE))

from baseline import nearest_rank, run_baseline  # noqa: E402
from capacity import run_capacity  # noqa: E402
from common import CheckError, exit_code_for, load_contract  # noqa: E402
from config_check import run_config  # noqa: E402
from cost import run_cost  # noqa: E402
from degrade import run_degrade  # noqa: E402
from selection import run_select  # noqa: E402

CONTRACT = load_contract(FIXTURES / "contract.json")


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


# ---- baseline ----


def test_baseline_ok_passes():
    result = run_baseline(FIXTURES / "fixture_baseline_ok.csv", CONTRACT)
    assert result["status"] == "ok"
    assert exit_code_for(result) == 0
    assert result["n"] == 12
    assert result["success_rate"] == 1.0
    assert result["timeout_rate"] == 0.0
    assert result["percentiles"]["ttft_s"]["p50"] == 0.37
    assert result["percentiles"]["ttft_s"]["p95"] == 0.45
    assert result["percentile_method"] == "nearest_rank"
    assert result["note"] == "测试夹具，不是数据集；不用于业务读数/不进入案例圣经"


def test_baseline_tail_shows_timeout_and_tail_latency():
    result = run_baseline(FIXTURES / "fixture_baseline_tail.csv", CONTRACT)
    # 2/16 = 0.125 > max_timeout_rate 0.1：超时率 fail，所以整体 fail。
    assert result["status"] == "fail"
    assert "timeout_rate" in result["failed"]
    assert result["n"] == 16
    assert result["success_rate"] == 0.875
    assert result["timeout_rate"] == 0.125
    # P50 仍接近常态，P95 被拉高：平均值与中位数掩盖不了尾部。
    assert result["percentiles"]["ttft_s"]["p50"] == 0.37
    assert result["percentiles"]["ttft_s"]["p95"] == 3.2
    assert result["percentiles"]["total_s"]["p95"] == 4.1


def test_baseline_bad_fails_and_skips_downstream():
    result = run_baseline(FIXTURES / "fixture_baseline_bad.csv", CONTRACT)
    assert result["status"] == "fail"
    assert "required_fields" in result["failed"]
    assert "allowed_status" in result["failed"]
    assert {"numeric_fields", "timeout_rate", "tpot_formula", "percentiles"} <= set(result["skipped"])
    assert exit_code_for(result) == 1


def test_baseline_tpot_formula_mismatch_fails(tmp_path: Path):
    csv_text = (FIXTURES / "fixture_baseline_ok.csv").read_text(encoding="utf-8")
    broken = csv_text.replace("FX-req-001,0.35,0.040,0.710,10,ok", "FX-req-001,0.35,0.090,0.710,10,ok")
    path = tmp_path / "baseline_bad_tpot.csv"
    path.write_text(broken, encoding="utf-8")
    result = run_baseline(path, CONTRACT)
    assert result["status"] == "fail"
    assert "tpot_formula" in result["failed"]


def test_baseline_min_samples_skips(tmp_path: Path):
    csv_text = (FIXTURES / "fixture_baseline_ok.csv").read_text(encoding="utf-8")
    header = [line for line in csv_text.splitlines() if line.startswith("request_id")][0]
    rows = [line for line in csv_text.splitlines() if line.startswith("FX-req-00")][:3]
    path = tmp_path / "baseline_small.csv"
    path.write_text("\n".join([header, *rows]) + "\n", encoding="utf-8")
    result = run_baseline(path, CONTRACT)
    ids = {item["id"]: item["status"] for item in result["checks"]}
    assert ids["min_samples"] == "skip"
    assert ids["percentiles"] == "skip"
    assert result["status"] == "ok_with_skip"
    assert exit_code_for(result) == 1


def test_baseline_missing_contract_section_raises():
    with pytest.raises(CheckError):
        run_baseline(FIXTURES / "fixture_baseline_ok.csv", {})


def test_nearest_rank_boundaries():
    assert nearest_rank([], 95) is None
    assert nearest_rank([1, 2, 3, 4], 50) == 2
    assert nearest_rank([1, 2, 3, 4], 95) == 4
    assert nearest_rank([1, 2, 3, 4], 100) == 4


# ---- cost ----


def test_cost_fixture_computes_unit_cost_and_sensitivity():
    result = run_cost(FIXTURES / "fixture_cost_params.json", CONTRACT)
    assert result["status"] == "ok"
    assert exit_code_for(result) == 0
    # 2 实例 × 1 GPU × 12 × 720h = 17280；有效 token = 2 × 800 × 0.5 × 720 × 3600 = 2.0736e9
    # 每百万 token = 17280 / 2.0736e9 × 1e6 = 8.333333...
    assert result["cost_per_unit"] == pytest.approx(8.333333, abs=1e-4)
    assert len(result["sensitivity"]) == 4
    variants = {item["variant"]: item for item in result["sensitivity"]}
    # 利用率下降到 0.4：成本按 0.5/0.4 放大
    assert variants["utilization_down"]["cost_per_unit"] > result["cost_per_unit"]
    assert variants["utilization_up"]["cost_per_unit"] < result["cost_per_unit"]
    assert "示例参数" in result["example_notice"]


def test_cost_missing_param_raises(tmp_path: Path):
    data = json.loads((FIXTURES / "fixture_cost_params.json").read_text(encoding="utf-8"))
    data.pop("utilization")
    path = _write_json(tmp_path, "cost_missing.json", data)
    with pytest.raises(CheckError):
        run_cost(path, CONTRACT)


def test_cost_zero_utilization_raises(tmp_path: Path):
    data = json.loads((FIXTURES / "fixture_cost_params.json").read_text(encoding="utf-8"))
    data["utilization"] = 0
    path = _write_json(tmp_path, "cost_zero_util.json", data)
    with pytest.raises(CheckError):
        run_cost(path, CONTRACT)


def test_cost_missing_sensitivity_is_skip(tmp_path: Path):
    data = json.loads((FIXTURES / "fixture_cost_params.json").read_text(encoding="utf-8"))
    data.pop("sensitivity")
    path = _write_json(tmp_path, "cost_no_sens.json", data)
    result = run_cost(path, CONTRACT)
    assert result["status"] == "ok_with_skip"
    assert "sensitivity" in result["skipped"]
    assert exit_code_for(result) == 1


def test_cost_sensitivity_variant_out_of_range_is_skip(tmp_path: Path):
    data = json.loads((FIXTURES / "fixture_cost_params.json").read_text(encoding="utf-8"))
    data["utilization"] = 0.95
    data["sensitivity"]["utilization_delta"] = 0.1
    path = _write_json(tmp_path, "cost_sens_out_of_range.json", data)
    result = run_cost(path, CONTRACT)
    assert result["status"] == "ok_with_skip"
    assert "sensitivity_variant" in result["skipped"]
    assert result["sensitivity_skipped"] == ["utilization_up"]


# ---- capacity ----


def test_capacity_fixture_instances_and_headroom():
    result = run_capacity(FIXTURES / "fixture_capacity_scenario.json", CONTRACT)
    assert result["status"] == "ok"
    assert result["required_instances"] == 2
    assert result["headroom"]["base_demand_tokens_per_second"] == pytest.approx(800.0)
    assert result["headroom"]["peak_demand_tokens_per_second"] == pytest.approx(1040.0)
    assert result["headroom"]["aggregate_capacity_tokens_per_second"] == pytest.approx(1600.0)
    # 按 P95 输出长度：2×700=1400 token/s 常态，×1.3=1820 → 3 实例
    assert result["p95_required_instances"] == 3
    assert result["max_concurrency_usage"]["required_inflight_example"] == 4
    assert result["max_concurrency_usage"]["status"] == "pass"


def test_capacity_zero_headroom_raises(tmp_path: Path):
    data = json.loads((FIXTURES / "fixture_capacity_scenario.json").read_text(encoding="utf-8"))
    data["headroom_ratio"] = 0
    path = _write_json(tmp_path, "cap_zero_headroom.json", data)
    with pytest.raises(CheckError):
        run_capacity(path, CONTRACT)


def test_capacity_p95_below_avg_fails(tmp_path: Path):
    data = json.loads((FIXTURES / "fixture_capacity_scenario.json").read_text(encoding="utf-8"))
    data["p95_output_tokens"] = 300
    path = _write_json(tmp_path, "cap_bad_p95.json", data)
    result = run_capacity(path, CONTRACT)
    assert result["status"] == "fail"
    assert "output_tokens_consistent" in result["failed"]


def test_capacity_missing_latency_skips_concurrency(tmp_path: Path):
    data = json.loads((FIXTURES / "fixture_capacity_scenario.json").read_text(encoding="utf-8"))
    data.pop("avg_latency_s")
    path = _write_json(tmp_path, "cap_no_latency.json", data)
    result = run_capacity(path, CONTRACT)
    assert result["status"] == "ok_with_skip"
    assert "concurrency" in result["skipped"]


# ---- config ----


def test_config_fixture_passes():
    result = run_config(FIXTURES / "fixture_config_ok.json", CONTRACT)
    assert result["status"] == "ok"
    assert exit_code_for(result) == 0
    ids = {item["id"]: item["status"] for item in result["checks"]}
    assert ids["required_fields"] == "pass"
    assert ids["listen_port"] == "pass"
    assert ids["max_output_within_context"] == "pass"
    assert ids["retry_budget_vs_timeout"] == "pass"
    assert ids["readiness_timeout_vs_load"] == "pass"
    assert ids["endpoints"] == "pass"
    assert ids["metric_fields"] == "pass"


def test_config_bad_fails_expected_checks():
    result = run_config(FIXTURES / "fixture_config_bad.json", CONTRACT)
    assert result["status"] == "fail"
    expected = {
        "max_output_within_context",
        "max_concurrency",
        "timeouts",
        "retry_budget_vs_timeout",
        "readiness_timeout_vs_load",
        "endpoints",
        "log_fields",
        "secret_refs",
        "plaintext_secret_scan",
    }
    assert expected <= set(result["failed"])


def test_config_same_liveness_and_readiness_fails(tmp_path: Path):
    data = json.loads((FIXTURES / "fixture_config_ok.json").read_text(encoding="utf-8"))
    data["endpoints"]["readiness_path"] = data["endpoints"]["liveness_path"]
    path = _write_json(tmp_path, "config_same_endpoints.json", data)
    result = run_config(path, CONTRACT)
    assert result["status"] == "fail"
    assert "endpoints" in result["failed"]


def test_config_missing_metric_fields_is_skip(tmp_path: Path):
    data = json.loads((FIXTURES / "fixture_config_ok.json").read_text(encoding="utf-8"))
    data.pop("metric_fields")
    path = _write_json(tmp_path, "config_no_metrics.json", data)
    result = run_config(path, CONTRACT)
    assert result["status"] == "ok_with_skip"
    assert result["skipped"] == ["metric_fields"]
    assert exit_code_for(result) == 1


def test_config_placeholder_fails(tmp_path: Path):
    data = json.loads((FIXTURES / "fixture_config_ok.json").read_text(encoding="utf-8"))
    data["model_version"] = "CHANGE_ME"
    path = _write_json(tmp_path, "config_placeholder.json", data)
    result = run_config(path, CONTRACT)
    assert "placeholders" in result["failed"]


def test_config_negative_queue_limit_fails(tmp_path: Path):
    data = json.loads((FIXTURES / "fixture_config_ok.json").read_text(encoding="utf-8"))
    data["queue_limit"] = -1
    path = _write_json(tmp_path, "config_bad_queue.json", data)
    result = run_config(path, CONTRACT)
    assert "queue_limit" in result["failed"]


def test_config_bad_listen_port_fails(tmp_path: Path):
    data = json.loads((FIXTURES / "fixture_config_ok.json").read_text(encoding="utf-8"))
    data["listen_port"] = 70000
    path = _write_json(tmp_path, "config_bad_port.json", data)
    result = run_config(path, CONTRACT)
    assert "listen_port" in result["failed"]


# ---- degrade ----


def test_degrade_fixture_triggers_steps_and_checks_gates():
    result = run_degrade(FIXTURES / "fixture_degrade_thresholds.json", CONTRACT)
    statuses = {item["id"]: item["status"] for item in result["checks"]}
    assert statuses["recovery"] == "pass"
    assert statuses["rollback"] == "pass"
    assert statuses["quality_gate"] == "pass"
    assert result["effective_step"] == "async_or_cache"
    assert result["triggered_steps"] == [
        "queue_wait",
        "shorten_output",
        "smaller_or_quantized_model",
        "async_or_cache",
    ]
    assert result["not_triggered_is_not_verified"] is True
    assert result["quality_gate"]["quality_gate"] == "required"


def test_degrade_missing_threshold_raises(tmp_path: Path):
    data = json.loads((FIXTURES / "fixture_degrade_thresholds.json").read_text(encoding="utf-8"))
    data["thresholds"].pop("p95_slo_s")
    path = _write_json(tmp_path, "degrade_missing_threshold.json", data)
    with pytest.raises(CheckError):
        run_degrade(path, CONTRACT)


def test_degrade_missing_ladder_step_raises(tmp_path: Path):
    data = json.loads((FIXTURES / "fixture_degrade_thresholds.json").read_text(encoding="utf-8"))
    data["ladder"] = data["ladder"][:-1]
    path = _write_json(tmp_path, "degrade_short_ladder.json", data)
    with pytest.raises(CheckError):
        run_degrade(path, CONTRACT)


def test_degrade_missing_observation_is_skip(tmp_path: Path):
    data = json.loads((FIXTURES / "fixture_degrade_thresholds.json").read_text(encoding="utf-8"))
    data.pop("observation")
    path = _write_json(tmp_path, "degrade_no_obs.json", data)
    result = run_degrade(path, CONTRACT)
    ids = {item["id"]: item["status"] for item in result["checks"]}
    assert ids["observation"] == "skip"
    assert result["status"] == "ok_with_skip"
    assert exit_code_for(result) == 1


def test_degrade_quantized_without_quality_gate_fails(tmp_path: Path):
    data = json.loads((FIXTURES / "fixture_degrade_thresholds.json").read_text(encoding="utf-8"))
    data["degraded_version"]["quality_gate"] = "optional"
    path = _write_json(tmp_path, "degrade_no_gate.json", data)
    result = run_degrade(path, CONTRACT)
    assert result["status"] == "fail"
    assert "quality_gate" in result["failed"]


def test_degrade_missing_rollback_is_skip(tmp_path: Path):
    data = json.loads((FIXTURES / "fixture_degrade_thresholds.json").read_text(encoding="utf-8"))
    data.pop("rollback")
    path = _write_json(tmp_path, "degrade_no_rollback.json", data)
    result = run_degrade(path, CONTRACT)
    assert result["status"] == "ok_with_skip"
    assert "rollback" in result["skipped"]


# ---- select ----


def test_select_fixture_three_scenarios():
    result = run_select(FIXTURES / "fixture_select_scenarios.json", CONTRACT)
    assert result["status"] == "ok"
    by_id = {item["scenario_id"]: item for item in result["scenarios"]}
    online = by_id["FX-online-low-latency"]
    assert online["recommended_form"] == "online_serving"
    # 7B × 2 字节 = 14GB <= 16GB：保持基线精度
    assert online["quantization"]["quantization"] == "fp16"
    assert online["quality_gate"] == "not_required_by_quantization_choice"
    batch = by_id["FX-offline-batch"]
    assert batch["recommended_form"] == "offline_batch"
    # 7B × 2 = 14GB > 8GB：按契约选项顺序降到 fp8（1 字节/参数 = 7GB）
    assert batch["quantization"]["quantization"] == "fp8"
    assert batch["quality_gate"] == "required"
    assert batch["quality_gate_ref"] == "评测协议与回归门禁（按名称引用，不写读数）"
    managed = by_id["FX-low-volume-managed"]
    assert managed["recommended_form"] == "managed_api"
    assert managed["quantization"]["quantization"] == "not_applicable"
    assert managed["quality_gate"] == "not_required_by_quantization_choice"


def test_select_restricted_data_rejects_managed_api(tmp_path: Path):
    data = json.loads((FIXTURES / "fixture_select_scenarios.json").read_text(encoding="utf-8"))
    data["scenarios"] = [
        {
            "scenario_id": "FX-restricted",
            "sla_latency": "low",
            "load_shape": "online_realtime",
            "gpu_budget_gb": 16,
            "model_params_b": 7,
            "data_sensitivity": "restricted",
            "ops_capacity": "dedicated",
            "allowed_forms": ["managed_api"],
        }
    ]
    path = _write_json(tmp_path, "select_restricted.json", data)
    result = run_select(path, CONTRACT)
    assert result["status"] == "skip"
    rejected = result["scenarios"][0]["rejected_forms"]
    assert any("合规" in item["reason"] or "敏感度" in item["reason"] for item in rejected)


def test_select_missing_scenario_field_is_skip(tmp_path: Path):
    data = json.loads((FIXTURES / "fixture_select_scenarios.json").read_text(encoding="utf-8"))
    data["scenarios"][0].pop("sla_latency")
    path = _write_json(tmp_path, "select_missing_field.json", data)
    result = run_select(path, CONTRACT)
    first = result["scenarios"][0]
    assert first["status"] == "skip"
    assert "sla_latency" in first["reason"]


def test_select_empty_allowed_forms_raises(tmp_path: Path):
    data = json.loads((FIXTURES / "fixture_select_scenarios.json").read_text(encoding="utf-8"))
    data["scenarios"][0]["allowed_forms"] = []
    path = _write_json(tmp_path, "select_empty_forms.json", data)
    with pytest.raises(CheckError):
        run_select(path, CONTRACT)


# ---- CLI ----


def test_cli_each_command_exit_codes():
    cases = (
        ("baseline", "--input", str(FIXTURES / "fixture_baseline_ok.csv")),
        ("cost", "--params", str(FIXTURES / "fixture_cost_params.json")),
        ("capacity", "--scenario", str(FIXTURES / "fixture_capacity_scenario.json")),
        ("config", "--config", str(FIXTURES / "fixture_config_ok.json")),
        ("degrade", "--thresholds", str(FIXTURES / "fixture_degrade_thresholds.json")),
        ("select", "--scenarios", str(FIXTURES / "fixture_select_scenarios.json")),
    )
    for args in cases:
        result = _cli(*args)
        assert result.returncode == 0, (args, result.stderr)
        payload = json.loads(result.stdout)
        assert payload["command"] == args[0]
        assert payload["status"] == "ok"
        assert payload["note"] == "测试夹具，不是数据集；不用于业务读数/不进入案例圣经"


def test_cli_fail_exit_1():
    result = _cli("config", "--config", str(FIXTURES / "fixture_config_bad.json"))
    assert result.returncode == 1
    assert json.loads(result.stdout)["status"] == "fail"


def test_cli_skip_exit_1(tmp_path: Path):
    data = json.loads((FIXTURES / "fixture_config_ok.json").read_text(encoding="utf-8"))
    data.pop("metric_fields")
    path = _write_json(tmp_path, "config_no_metrics.json", data)
    result = _cli("config", "--config", str(path))
    assert result.returncode == 1
    assert json.loads(result.stdout)["status"] == "ok_with_skip"


def test_cli_missing_file_exit_2():
    result = _cli("baseline", "--input", str(FIXTURES / "does_not_exist.csv"))
    assert result.returncode == 2
    assert "error:" in result.stderr


def test_cli_bad_contract_exit_2(tmp_path: Path):
    bad = _write_json(tmp_path, "contract.json", {"baseline": {"required_fields": []}})
    result = _cli("capacity", "--scenario", str(FIXTURES / "fixture_capacity_scenario.json"), "--contract", str(bad))
    assert result.returncode == 2


def test_cli_out_writes_json(tmp_path: Path):
    out = tmp_path / "reports" / "select.json"
    result = _cli("select", "--scenarios", str(FIXTURES / "fixture_select_scenarios.json"), "--out", str(out))
    assert result.returncode == 0
    assert json.loads(out.read_text(encoding="utf-8"))["command"] == "select"
