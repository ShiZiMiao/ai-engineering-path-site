"""B12 软件测试：评审编排（只读调用公共模块 inference-deploy）、过载副本演练、
B2 回归门禁接入与练习断言。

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
EVAL_FIXTURES = BASE.parents[1] / "common" / "evaluation" / "fixtures"
if str(BASE) not in sys.path:
    sys.path.insert(0, str(BASE))

import practice  # noqa: E402
import serving_review  # noqa: E402


def _skip_if_not_implemented(fn):
    try:
        return fn()
    except NotImplementedError as exc:
        pytest.skip(str(exc))


def test_review_run_all_ok():
    result = serving_review.run_review()
    assert result["status"] == "ok"
    assert result["summary"]["total"] == 6
    assert result["summary"]["ok"] == 6
    assert result["summary"]["fail"] == 0
    assert result["summary"]["error"] == 0
    assert serving_review.exit_code_for(result["status"]) == 0
    by_stage = {item["stage"]: item for item in result["stages"]}
    assert by_stage["baseline"]["n"] == 12
    assert by_stage["degrade"]["triggered_steps"] == [
        "queue_wait",
        "shorten_output",
        "smaller_or_quantized_model",
        "async_or_cache",
    ]


def test_review_bad_config_fails_exit_1():
    bad = str(COMMON / "fixtures" / "fixture_config_bad.json")
    result = serving_review.run_review(["config"], {"config": bad})
    assert result["status"] == "fail"
    assert serving_review.exit_code_for(result["status"]) == 1
    assert result["stages"][0]["returncode"] == 1
    assert "max_output_within_context" in result["stages"][0]["failed"]


def test_review_missing_input_is_error_exit_2():
    result = serving_review.run_review(["config"], {"config": str(BASE / "out" / "does_not_exist.json")})
    assert result["status"] == "error"
    assert serving_review.exit_code_for(result["status"]) == 2
    assert result["stages"][0]["returncode"] == 2


def test_review_unknown_stage_raises():
    with pytest.raises(ValueError):
        serving_review.run_review(["not_a_stage"])


def test_review_relative_path_resolves_from_caller_cwd():
    rel = "../../common/inference-deploy/fixtures/fixture_config_bad.json"
    result = serving_review.run_review(["config"], {"config": rel}, cwd=BASE)
    assert result["status"] == "fail"
    assert result["stages"][0]["returncode"] == 1


def test_overload_prepares_copies_and_does_not_touch_source(tmp_path: Path):
    source_before = (COMMON / "fixtures" / "fixture_capacity_scenario.json").read_text(encoding="utf-8")
    prepared = serving_review.prepare_overload(tmp_path)
    for key in ("capacity", "config", "degrade", "cost"):
        assert Path(prepared[key]).exists()
    assert (COMMON / "fixtures" / "fixture_capacity_scenario.json").read_text(encoding="utf-8") == source_before
    capacity = json.loads(Path(prepared["capacity"]).read_text(encoding="utf-8"))
    assert capacity["max_concurrency"] == 1
    assert capacity["tokens_per_second"] == 400


def test_overload_review_shows_fail_and_skip_exit_1(tmp_path: Path):
    prepared = serving_review.prepare_overload(tmp_path)
    result = serving_review.run_review(["cost", "capacity", "config", "degrade"], prepared)
    by_stage = {item["stage"]: item for item in result["stages"]}
    assert by_stage["cost"]["status"] == "ok_with_skip"
    assert by_stage["cost"]["returncode"] == 1
    assert "sensitivity" in by_stage["cost"]["skipped"]
    assert by_stage["capacity"]["status"] == "fail"
    assert by_stage["capacity"]["returncode"] == 1
    assert by_stage["config"]["status"] == "ok"
    assert by_stage["degrade"]["status"] == "ok"
    assert by_stage["degrade"]["effective_step"] == "queue_wait"
    assert by_stage["degrade"]["triggered_steps"] == ["queue_wait"]
    assert result["status"] == "fail"
    assert serving_review.exit_code_for(result["status"]) == 1


def test_overload_keep_existing_preserves_hand_edits(tmp_path: Path):
    prepared = serving_review.prepare_overload(tmp_path)
    capacity_path = Path(prepared["capacity"])
    data = json.loads(capacity_path.read_text(encoding="utf-8"))
    data["tokens_per_second"] = 800
    data["max_concurrency"] = 8
    capacity_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    reused = serving_review.existing_overload(tmp_path)
    assert json.loads(Path(reused["capacity"]).read_text(encoding="utf-8"))["tokens_per_second"] == 800
    result = serving_review.run_review(["capacity"], reused)
    assert result["status"] == "ok"


def test_existing_overload_missing_copies_raises(tmp_path: Path):
    with pytest.raises(FileNotFoundError):
        serving_review.existing_overload(tmp_path)


def test_gate_requires_degrade_stage():
    with pytest.raises(ValueError):
        serving_review.run_review(["baseline"], gate={})
    assert serving_review.main(["--gate", "--stages", "baseline"]) == 2


def test_gate_candidate_alias_matches_gate_candidate(tmp_path: Path):
    degraded = str(EVAL_FIXTURES / "fixture_candidate_degraded.json")
    out_path = tmp_path / "degrade_gated.json"
    args = serving_review.build_parser().parse_args(["--gate", "--candidate", degraded, "--gate-out", str(out_path)])
    assert args.gate_candidate == degraded
    result = serving_review.run_review(
        ["degrade"],
        gate={"candidate": degraded, "out": str(out_path)},
    )
    assert result["gate"]["status"] == "fail"
    assert result["status"] == "fail"


def test_gate_pass_writes_copy_and_keeps_sources(tmp_path: Path):
    degrade_source = (COMMON / "fixtures" / "fixture_degrade_thresholds.json").read_text(encoding="utf-8")
    out_path = tmp_path / "degrade_gated.json"
    result = serving_review.run_review(["degrade"], gate={"out": str(out_path)})
    assert result["status"] == "ok"
    assert result["gate"]["status"] == "pass"
    assert serving_review.exit_code_for(result["status"]) == 0
    assert result["stages"][0]["status"] == "ok"
    assert out_path.exists()
    data = json.loads(out_path.read_text(encoding="utf-8"))
    assert data["degraded_version"]["quality_gate"] == "required"
    evidence = data["degraded_version"]["evaluation_evidence"]
    assert isinstance(evidence, str) and "status=pass" in evidence
    assert "accuracy" not in evidence and "0.8" not in evidence
    assert (COMMON / "fixtures" / "fixture_degrade_thresholds.json").read_text(encoding="utf-8") == degrade_source


def test_gate_degraded_candidate_blocks_exit_1(tmp_path: Path):
    out_path = tmp_path / "degrade_gated.json"
    result = serving_review.run_review(
        ["degrade"],
        gate={
            "candidate": str(EVAL_FIXTURES / "fixture_candidate_degraded.json"),
            "out": str(out_path),
        },
    )
    assert result["gate"]["status"] == "fail"
    assert result["gate"]["returncode"] == 1
    assert result["stages"][0]["status"] == "ok"
    assert result["status"] == "fail"
    assert serving_review.exit_code_for(result["status"]) == 1
    data = json.loads(out_path.read_text(encoding="utf-8"))
    assert "status=fail" in data["degraded_version"]["evaluation_evidence"]
    assert data["degraded_version"]["quality_gate"] == "required"


def test_gate_skip_exit_0_in_public_but_blocks_in_b12(tmp_path: Path):
    baseline = tmp_path / "baseline.json"
    candidate = tmp_path / "candidate.json"
    baseline.write_text(json.dumps({"metrics": {"accuracy": 0.8}}), encoding="utf-8")
    candidate.write_text(json.dumps({"metrics": {"accuracy": 0.81, "extra_metric": 0.5}}), encoding="utf-8")
    out_path = tmp_path / "degrade_gated.json"
    result = serving_review.run_review(
        ["degrade"],
        gate={"baseline": str(baseline), "candidate": str(candidate), "out": str(out_path)},
    )
    assert result["gate"]["status"] == "skip"
    assert result["gate"]["returncode"] == 0
    assert result["stages"][0]["status"] == "ok"
    assert result["status"] == "fail"
    assert serving_review.exit_code_for(result["status"]) == 1
    data = json.loads(out_path.read_text(encoding="utf-8"))
    assert "status=skip" in data["degraded_version"]["evaluation_evidence"]


def test_gate_missing_candidate_is_error_exit_2(tmp_path: Path):
    result = serving_review.run_review(
        ["degrade"],
        gate={"candidate": str(tmp_path / "does_not_exist.json"), "out": str(tmp_path / "degrade_gated.json")},
    )
    assert result["gate"]["status"] == "error"
    assert result["status"] == "error"
    assert serving_review.exit_code_for(result["status"]) == 2


def test_overall_status_rules():
    assert serving_review.overall_status([{"status": "ok", "returncode": 0}]) == "ok"
    assert (
        serving_review.overall_status([{"status": "ok", "returncode": 0}, {"status": "ok_with_skip", "returncode": 1}])
        == "ok_with_skip"
    )
    assert serving_review.overall_status([{"status": "skip", "returncode": 1}]) == "skip"
    assert (
        serving_review.overall_status([{"status": "fail", "returncode": 1}, {"status": "ok", "returncode": 0}])
        == "fail"
    )
    assert (
        serving_review.overall_status([{"status": "error", "returncode": 2}, {"status": "fail", "returncode": 1}])
        == "error"
    )
    ok = [{"status": "ok", "returncode": 0}]
    assert serving_review.overall_status(ok, {"status": "pass"}) == "ok"
    assert serving_review.overall_status(ok, {"status": "fail"}) == "fail"
    assert serving_review.overall_status(ok, {"status": "skip"}) == "fail"
    assert serving_review.overall_status(ok, {"status": "error"}) == "error"
    assert serving_review.gate_blocks({"status": "pass"}) is False
    assert serving_review.gate_blocks({"status": "skip"}) is True
    assert serving_review.exit_code_for("ok") == 0
    assert serving_review.exit_code_for("ok_with_skip") == 1
    assert serving_review.exit_code_for("fail") == 1
    assert serving_review.exit_code_for("error") == 2


def test_triage_symptom_assertions():
    assert _skip_if_not_implemented(lambda: practice.triage_symptom("ttft_high")) == "queue_and_prefill"
    assert practice.triage_symptom("oom") == "vram_and_concurrency"
    assert practice.triage_symptom("p95_spike") == "tail_requests"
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


def test_required_instances_assertions():
    scenario = {
        "target_rps": 2.0,
        "headroom_ratio": 0.3,
        "avg_output_tokens": 400,
        "p95_output_tokens": 700,
        "tokens_per_second": 800,
    }
    value = _skip_if_not_implemented(lambda: practice.required_instances(scenario))
    assert value == (2, 3)
    with pytest.raises(ValueError):
        practice.required_instances({})
    with pytest.raises(ValueError):
        practice.required_instances({**scenario, "p95_output_tokens": 300})
