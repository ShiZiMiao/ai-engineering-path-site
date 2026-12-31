"""C4 软件测试：串场演练（只读调用公共模块 inference-deploy）、过载副本演练与练习断言。

所有夹具均为**测试夹具，不是数据集；不用于业务读数/不进入案例圣经**；
成本/容量参数是示例参数，不是报价、不是实测。不联网、不调用推理引擎、不使用 GPU。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

BASE = Path(__file__).resolve().parents[1]
COMMON = BASE.parents[1] / "common" / "inference-deploy"
if str(BASE) not in sys.path:
    sys.path.insert(0, str(BASE))

import practice  # noqa: E402
import serving_drill  # noqa: E402


def _skip_if_not_implemented(fn):
    try:
        return fn()
    except NotImplementedError as exc:
        pytest.skip(str(exc))


def test_drill_run_all_ok():
    result = serving_drill.run_drill()
    assert result["status"] == "ok"
    assert result["summary"]["total"] == 6
    assert result["summary"]["ok"] == 6
    assert result["summary"]["fail"] == 0
    assert result["summary"]["error"] == 0
    assert serving_drill.exit_code_for(result["status"]) == 0
    by_stage = {item["stage"]: item for item in result["stages"]}
    assert by_stage["baseline"]["n"] == 12
    assert by_stage["degrade"]["triggered_steps"] == [
        "queue_wait",
        "shorten_output",
        "smaller_or_quantized_model",
        "async_or_cache",
    ]


def test_drill_bad_config_fails_exit_1():
    bad = str(COMMON / "fixtures" / "fixture_config_bad.json")
    result = serving_drill.run_drill(["config"], {"config": bad})
    assert result["status"] == "fail"
    assert serving_drill.exit_code_for(result["status"]) == 1
    assert result["stages"][0]["returncode"] == 1
    assert "max_output_within_context" in result["stages"][0]["failed"]


def test_drill_missing_input_is_error_exit_2():
    result = serving_drill.run_drill(["config"], {"config": str(BASE / "out" / "does_not_exist.json")})
    assert result["status"] == "error"
    assert serving_drill.exit_code_for(result["status"]) == 2
    assert result["stages"][0]["returncode"] == 2


def test_drill_unknown_stage_raises():
    with pytest.raises(ValueError):
        serving_drill.run_drill(["not_a_stage"])


def test_drill_relative_path_resolves_from_caller_cwd():
    rel = "../../common/inference-deploy/fixtures/fixture_config_bad.json"
    result = serving_drill.run_drill(["config"], {"config": rel}, cwd=BASE)
    assert result["status"] == "fail"
    assert result["stages"][0]["returncode"] == 1


def test_overload_prepares_copies_and_does_not_touch_source(tmp_path: Path):
    source_before = (COMMON / "fixtures" / "fixture_capacity_scenario.json").read_text(encoding="utf-8")
    prepared = serving_drill.prepare_overload(tmp_path)
    for key in ("capacity", "config", "degrade", "cost"):
        assert Path(prepared[key]).exists()
    assert (COMMON / "fixtures" / "fixture_capacity_scenario.json").read_text(encoding="utf-8") == source_before
    capacity = json.loads(Path(prepared["capacity"]).read_text(encoding="utf-8"))
    assert capacity["max_concurrency"] == 1
    assert capacity["tokens_per_second"] == 400


def test_overload_drill_shows_fail_and_skip_exit_1(tmp_path: Path):
    prepared = serving_drill.prepare_overload(tmp_path)
    result = serving_drill.run_drill(["cost", "capacity", "config", "degrade"], prepared)
    by_stage = {item["stage"]: item for item in result["stages"]}
    # cost 副本缺 sensitivity：ok_with_skip，退出 1（skip 不算通过）
    assert by_stage["cost"]["status"] == "ok_with_skip"
    assert by_stage["cost"]["returncode"] == 1
    assert "sensitivity" in by_stage["cost"]["skipped"]
    # capacity 副本并发上限调小：在途并发超聚合上限 → fail，退出 1
    assert by_stage["capacity"]["status"] == "fail"
    assert by_stage["capacity"]["returncode"] == 1
    # config 副本缩短输出、调小并发但约束仍自洽：ok
    assert by_stage["config"]["status"] == "ok"
    # degrade 副本观测只超队列阈值：只触发第一档，退出 0
    assert by_stage["degrade"]["status"] == "ok"
    assert by_stage["degrade"]["effective_step"] == "queue_wait"
    assert by_stage["degrade"]["triggered_steps"] == ["queue_wait"]
    assert result["status"] == "fail"
    assert serving_drill.exit_code_for(result["status"]) == 1


def test_overload_keep_existing_preserves_hand_edits(tmp_path: Path):
    prepared = serving_drill.prepare_overload(tmp_path)
    capacity_path = Path(prepared["capacity"])
    data = json.loads(capacity_path.read_text(encoding="utf-8"))
    data["tokens_per_second"] = 800
    data["max_concurrency"] = 8
    capacity_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    reused = serving_drill.existing_overload(tmp_path)
    assert json.loads(Path(reused["capacity"]).read_text(encoding="utf-8"))["tokens_per_second"] == 800
    result = serving_drill.run_drill(["capacity"], reused)
    assert result["status"] == "ok"


def test_existing_overload_missing_copies_raises(tmp_path: Path):
    with pytest.raises(FileNotFoundError):
        serving_drill.existing_overload(tmp_path)


def test_overall_status_rules():
    assert serving_drill.overall_status([{"status": "ok", "returncode": 0}]) == "ok"
    assert (
        serving_drill.overall_status([{"status": "ok", "returncode": 0}, {"status": "ok_with_skip", "returncode": 1}])
        == "ok_with_skip"
    )
    assert serving_drill.overall_status([{"status": "ok_with_skip", "returncode": 1}]) == "ok_with_skip"
    assert serving_drill.overall_status([{"status": "skip", "returncode": 1}]) == "skip"
    assert (
        serving_drill.overall_status([{"status": "fail", "returncode": 1}, {"status": "ok", "returncode": 0}]) == "fail"
    )
    assert (
        serving_drill.overall_status([{"status": "error", "returncode": 2}, {"status": "fail", "returncode": 1}])
        == "error"
    )
    assert serving_drill.exit_code_for("ok") == 0
    assert serving_drill.exit_code_for("ok_with_skip") == 1
    assert serving_drill.exit_code_for("skip") == 1
    assert serving_drill.exit_code_for("fail") == 1
    assert serving_drill.exit_code_for("error") == 2


def test_triage_symptom_assertions():
    assert _skip_if_not_implemented(lambda: practice.triage_symptom("ttft_high")) == "queue_and_prefill"
    assert practice.triage_symptom("oom") == "vram_and_concurrency"
    assert practice.triage_symptom("tpot_high") == "decode_and_concurrency"
    assert practice.triage_symptom("p95_spike") == "tail_requests"
    assert practice.triage_symptom("retry_storm") == "timeouts_and_retries"
    assert practice.triage_symptom("readiness_misjudge") == "health_vs_readiness"
    with pytest.raises(ValueError):
        practice.triage_symptom("unknown")


def test_can_degrade_assertions():
    ok = {
        "degraded_version": {
            "version_ref": "fixture-model-a-int4",
            "quality_gate": "required",
            "evaluation_evidence": "按评测协议复验并接入回归门",
        },
        "rollback": {
            "previous_version": "0.4.0",
            "trigger": "错误率超阈",
            "checklist": ["切回主版本配置引用"],
        },
    }
    _skip_if_not_implemented(lambda: practice.can_degrade(ok))
    assert practice.can_degrade(ok) == (True, [])
    blocked, reasons = practice.can_degrade(
        {**ok, "degraded_version": {**ok["degraded_version"], "quality_gate": "optional"}}
    )
    assert blocked is False and reasons
    blocked, reasons = practice.can_degrade(
        {**ok, "degraded_version": {**ok["degraded_version"], "evaluation_evidence": ""}}
    )
    assert blocked is False and reasons
    blocked, reasons = practice.can_degrade({**ok, "rollback": {"previous_version": "0.4.0"}})
    assert blocked is False and reasons
    blocked, reasons = practice.can_degrade({})
    assert blocked is False and reasons


def test_cost_per_million_tokens_assertions():
    params = {
        "hourly_cost_per_gpu_example": 12.0,
        "gpu_per_instance": 1,
        "instances": 2,
        "utilization": 0.5,
        "tokens_per_second": 800,
        "hours": 720,
        "units": 1000000,
    }
    value = _skip_if_not_implemented(lambda: practice.cost_per_million_tokens(params))
    assert value == pytest.approx(8.333333, abs=1e-4)
    with pytest.raises(ValueError):
        practice.cost_per_million_tokens({})
    with pytest.raises(ValueError):
        practice.cost_per_million_tokens({**params, "utilization": 0})


def test_fired_steps_assertions():
    thresholds = {"queue_ratio_warn": 0.5, "p95_slo_s": 5.0, "error_rate_warn": 0.05}
    all_high = {"queue_ratio": 0.72, "p95_total_s": 6.4, "error_rate": 0.09}
    _skip_if_not_implemented(lambda: practice.fired_steps(all_high, thresholds))
    assert practice.fired_steps(all_high, thresholds) == [
        "queue_wait",
        "shorten_output",
        "smaller_or_quantized_model",
        "async_or_cache",
    ]
    only_queue = {"queue_ratio": 0.6, "p95_total_s": 4.0, "error_rate": 0.02}
    assert practice.fired_steps(only_queue, thresholds) == ["queue_wait"]
    none_hit = {"queue_ratio": 0.3, "p95_total_s": 4.2, "error_rate": 0.01}
    assert practice.fired_steps(none_hit, thresholds) == []
    with pytest.raises(ValueError):
        practice.fired_steps({}, thresholds)
    with pytest.raises(ValueError):
        practice.fired_steps(only_queue, {})
