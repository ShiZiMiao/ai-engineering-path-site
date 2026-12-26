"""practice.py 默认逐条 skip；填完一个 TODO 再删对应 skip。"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import practice

COMMON_FIXTURES = Path(__file__).resolve().parents[3] / "common" / "inference-deploy" / "fixtures"


def _skip_if_not_implemented(fn):
    try:
        return fn()
    except NotImplementedError as exc:
        pytest.skip(str(exc))


def test_triage_symptom_assertions():
    _skip_if_not_implemented(lambda: practice.triage_symptom("ttft_high"))
    assert practice.triage_symptom("ttft_high") == "queue_and_prefill"
    assert practice.triage_symptom("oom") == "vram_and_concurrency"
    assert practice.triage_symptom("p95_spike") == "tail_requests"
    assert practice.triage_symptom("retry_storm") == "timeouts_and_retries"
    assert practice.triage_symptom("readiness_misjudge") == "health_vs_readiness"
    assert practice.triage_symptom("config_not_effective") == "config_loaded"
    with pytest.raises(ValueError):
        practice.triage_symptom("unknown")


def test_cost_per_million_tokens_assertions():
    params = json.loads((COMMON_FIXTURES / "fixture_cost_params.json").read_text(encoding="utf-8"))
    _skip_if_not_implemented(lambda: practice.cost_per_million_tokens(params))
    assert practice.cost_per_million_tokens(params) == pytest.approx(8.333333, abs=1e-4)
    with pytest.raises(ValueError):
        practice.cost_per_million_tokens({})
    with pytest.raises(ValueError):
        practice.cost_per_million_tokens({**params, "utilization": 0})
    with pytest.raises(ValueError):
        practice.cost_per_million_tokens({**params, "utilization": 1.5})
    missing = {key: value for key, value in params.items() if key != "hours"}
    with pytest.raises(ValueError):
        practice.cost_per_million_tokens(missing)


def test_required_instances_assertions():
    scenario = json.loads((COMMON_FIXTURES / "fixture_capacity_scenario.json").read_text(encoding="utf-8"))
    result = _skip_if_not_implemented(lambda: practice.required_instances(scenario))
    assert result == (2, 3)
    with pytest.raises(ValueError):
        practice.required_instances({})
    with pytest.raises(ValueError):
        practice.required_instances({**scenario, "headroom_ratio": 0})
    with pytest.raises(ValueError):
        practice.required_instances({**scenario, "p95_output_tokens": 300})
    missing = {key: value for key, value in scenario.items() if key != "tokens_per_second"}
    with pytest.raises(ValueError):
        practice.required_instances(missing)


def test_can_degrade_assertions():
    degrade = json.loads((COMMON_FIXTURES / "fixture_degrade_thresholds.json").read_text(encoding="utf-8"))
    _skip_if_not_implemented(lambda: practice.can_degrade(degrade))
    assert practice.can_degrade(degrade) == (True, [])
    blocked, reasons = practice.can_degrade(
        {**degrade, "degraded_version": {**degrade["degraded_version"], "quality_gate": "optional"}}
    )
    assert blocked is False and reasons
    blocked, reasons = practice.can_degrade(
        {**degrade, "degraded_version": {**degrade["degraded_version"], "evaluation_evidence": ""}}
    )
    assert blocked is False and reasons
    blocked, reasons = practice.can_degrade({**degrade, "rollback": {"previous_version": "0.4.0"}})
    assert blocked is False and reasons
    blocked, reasons = practice.can_degrade({})
    assert blocked is False and reasons
