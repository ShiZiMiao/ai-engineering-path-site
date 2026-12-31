"""practice.py 默认逐条 skip；填完一个 TODO 再删对应 skip。"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import practice

COMMON_FIXTURES = Path(__file__).resolve().parents[3] / "common" / "monitoring-mlops" / "fixtures"


def _skip_if_not_implemented(fn):
    try:
        return fn()
    except NotImplementedError as exc:
        pytest.skip(str(exc))


def test_triage_a_symptom_assertions():
    assert _skip_if_not_implemented(lambda: practice.triage_a_symptom("missing_request_log")) == "id_and_sampling"
    assert practice.triage_a_symptom("trace_broken") == "propagation_and_parent"
    assert practice.triage_a_symptom("metric_log_mismatch") == "clock_window_sampling"
    assert practice.triage_a_symptom("alert_storm") == "rules_dedup_silence"
    assert practice.triage_a_symptom("alert_missed") == "threshold_window_observations"
    assert practice.triage_a_symptom("no_recovery_notify") == "recovery_notification"
    assert practice.triage_a_symptom("rollback_still_alerting") == "version_and_config"
    assert practice.triage_a_symptom("drift_false_alarm_or_small_sample") == "schema_window_samples_bins"
    assert practice.triage_a_symptom("no_labels_quality_claim") == "label_coverage_delay_proxy"
    assert practice.triage_a_symptom("stale_cards") == "version_linkage"
    assert practice.triage_a_symptom("regression_skip_release") == "regression_gate_not_pass"
    with pytest.raises(ValueError):
        practice.triage_a_symptom("unknown")


def test_alert_rule_gaps_assertions():
    rules = json.loads((COMMON_FIXTURES / "fixture_slo_alert_rules.json").read_text(encoding="utf-8"))["rules"]
    ok_rule = rules[0]
    gaps = _skip_if_not_implemented(lambda: practice.alert_rule_gaps(ok_rule))
    assert gaps == []
    missing = {key: value for key, value in ok_rule.items() if key != "runbook_ref"}
    assert practice.alert_rule_gaps(missing) == ["runbook_ref"]
    bad = {
        **ok_rule,
        "comparator": "==",
        "window_s": 0,
        "severity": "critical",
        "recovery_condition": {"comparator": "<", "threshold": 0.01},
    }
    gaps = practice.alert_rule_gaps(bad)
    assert "comparator" in gaps and "window_s" in gaps and "severity" in gaps
    assert "recovery_condition.for_s" in gaps
    assert practice.alert_rule_gaps({}) == [
        "rule_id",
        "slo_id",
        "indicator",
        "comparator",
        "threshold",
        "window_s",
        "for_s",
        "severity",
        "recovery_condition",
        "runbook_ref",
    ]


def test_error_budget_assertions():
    result = _skip_if_not_implemented(lambda: practice.error_budget({"total": 1000, "bad": 4}, 0.99))
    assert result["bad_rate"] == 0.004
    assert result["allowed_bad_rate"] == 0.01
    assert result["error_budget_consumed"] == 0.4
    assert result["error_budget_remaining"] == 0.6
    assert result["budget_exhausted"] is False
    result = practice.error_budget({"total": 1000, "bad": 12}, 0.99)
    assert result["error_budget_consumed"] == 1.2
    assert result["error_budget_remaining"] == -0.2
    assert result["budget_exhausted"] is True
    with pytest.raises(ValueError):
        practice.error_budget({"total": 0, "bad": 0}, 0.99)
    with pytest.raises(ValueError):
        practice.error_budget({"total": 1000, "bad": 1200}, 0.99)
    with pytest.raises(ValueError):
        practice.error_budget({"total": 1000, "bad": -1}, 0.99)
    with pytest.raises(ValueError):
        practice.error_budget({"total": 1000}, 0.99)
    with pytest.raises(ValueError):
        practice.error_budget({"total": 1000, "bad": 0}, 1.0)


def test_should_rollback_first_assertions():
    base = {"impact_expanding": False, "has_rollbackable_change": False, "clues_narrowed": True}
    assert _skip_if_not_implemented(lambda: practice.should_rollback_first(base)) == "locate_first"
    assert practice.should_rollback_first({**base, "impact_expanding": True}) == "rollback_first"
    assert practice.should_rollback_first({**base, "has_rollbackable_change": True}) == "rollback_first"
    assert practice.should_rollback_first({**base, "impact_expanding": True, "rollback_ready": False}) == "locate_first"
    with pytest.raises(ValueError):
        practice.should_rollback_first({"impact_expanding": True})
    with pytest.raises(ValueError):
        practice.should_rollback_first({**base, "clues_narrowed": "yes"})
