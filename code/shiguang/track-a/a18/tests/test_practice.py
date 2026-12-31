"""practice.py 默认逐条 skip；填完一个 TODO 再删对应 skip。"""

from __future__ import annotations

import pytest

import practice


def _skip_if_not_implemented(fn):
    try:
        return fn()
    except NotImplementedError as exc:
        pytest.skip(str(exc))


def test_validate_event_assertions():
    good = {
        "event_id": "XE9001",
        "event_name": "draft_created",
        "event_time": 1800000600,
        "processing_time": 1800000610,
        "schema_version": "1.0",
        "seller_id": "XS0001",
        "draft_id": "XD0001",
    }
    assert _skip_if_not_implemented(lambda: practice.validate_event(good)) == []
    assert practice.validate_event({**good, "event_name": "draft_deleted"}) == ["unknown_event"]
    assert practice.validate_event({**good, "schema_version": "2.0"}) == ["schema_version_unsupported"]
    assert practice.validate_event({**good, "draft_id": None}) == ["missing_required_field"]
    assert practice.validate_event({**good, "event_time": True}) == ["field_type_mismatch"]
    assert practice.validate_event({**good, "request_id": 123}) == ["field_type_mismatch"]
    assert practice.validate_event({**good, "seller_phone": "x"}) == ["forbidden_pii_field"]
    late = {**good, "processing_time": good["event_time"] + 25 * 3600}
    assert practice.validate_event(late) == ["late_outside_window"]


def test_funnel_metrics_assertions():
    events = [
        {"event_id": "XE1", "event_name": "draft_created", "draft_id": "XD0001", "event_time": 1800000001},
        {"event_id": "XE2", "event_name": "draft_created", "draft_id": "XD0001", "event_time": 1800000002},
        {"event_id": "XE3", "event_name": "draft_created", "draft_id": "XD0002", "event_time": 1800000003},
        {"event_id": "XE4", "event_name": "draft_decided", "draft_id": "XD0001", "event_time": 1800000004},
        {"event_id": "XE5", "event_name": "item_published", "draft_id": "XD0001", "event_time": 1800000005},
    ]
    result = _skip_if_not_implemented(lambda: practice.funnel_metrics(events, {"min_slice": 2}))
    assert result["denominator"] == 2
    assert result["steps"][1]["rate_from_first"] == 0.5
    assert result["steps"][2]["rate_from_first"] == 0.5
    assert result["slice_status"] == "ok"
    assert result["conclusion_allowed"] is True
    empty = practice.funnel_metrics([])
    assert empty["denominator"] == 0
    assert empty["steps"][0]["rate_from_first"] is None
    assert empty["slice_status"] == "insufficient_slice"
    assert empty["conclusion_allowed"] is False
    narrow = practice.funnel_metrics(events, {"min_slice": 1, "window_start": 1800000000, "window_seconds": 2})
    assert narrow["events_in_window"] == 2
    assert narrow["denominator"] == 1


def test_feedback_closure_assertions():
    records = [
        {
            "feedback_id": "XF9001",
            "channel": "free_text",
            "category": "usability",
            "severity": "medium",
            "status": "closed",
            "owner": "ops-01",
            "created_at": 1800000000,
        },
        {
            "feedback_id": "XF9002",
            "channel": "ticket",
            "category": "bug",
            "severity": "high",
            "status": "duplicate",
            "owner": "ops-02",
            "created_at": 1800000100,
            "merged_into": "XF9001",
            "reason": "dup",
        },
        {
            "feedback_id": "XF9003",
            "channel": "ticket",
            "category": "bug",
            "severity": "high",
            "status": "new",
            "owner": "ops-02",
            "created_at": 1800000000,
        },
        {
            "feedback_id": "XF9004",
            "channel": "ticket",
            "category": "bug",
            "severity": "high",
            "status": "in_progress",
            "owner": "ops-03",
            "created_at": 1800000000,
        },
        {
            "feedback_id": "XF9005",
            "channel": "ticket",
            "category": "bug",
            "severity": "low",
            "status": "new",
            "owner": "ops-03",
            "created_at": 1800000000,
            "action": "auto_fix",
        },
    ]
    result = _skip_if_not_implemented(lambda: practice.feedback_closure(records, now=1800000000 + 80 * 3600))
    assert result["total"] == 5
    assert result["terminal_count"] == 2
    assert result["closure_rate"] == 0.4
    assert result["unclosed_ids"] == ["XF9003", "XF9004", "XF9005"]
    assert result["overdue_open"] == ["XF9003", "XF9004"]
    assert result["valid"] is False
    assert result["invalid"] == [{"feedback_id": "XF9005", "reasons": ["unknown_action"]}]
    assert result["merged"] == [{"feedback_id": "XF9002", "into": "XF9001", "reason": "dup"}]
    empty = practice.feedback_closure([])
    assert empty["closure_rate"] is None
    assert empty["valid"] is True


def test_rollout_decision_assertions():
    good_obs = {
        "error_rate": 0.01,
        "negative_feedback_rate": 0.05,
        "p95_ms": 1000,
        "cost_per_1000": 3.0,
        "reject_rate": 0.2,
    }
    result = _skip_if_not_implemented(lambda: practice.rollout_decision(True, good_obs, None, True))
    assert result == ("expand", [])
    assert practice.rollout_decision(False, good_obs, None, True) == ("hold", ["data_quality_issue"])
    assert practice.rollout_decision(True, {**good_obs, "error_rate": 0.09}, None, True) == (
        "rollback",
        ["guardrail_breached:error_rate"],
    )
    assert practice.rollout_decision(True, good_obs, None, False) == ("hold", ["primary_metric_below_target"])
    assert practice.rollout_decision(True, good_obs, None, None) == ("hold", ["insufficient_sample"])
    assert practice.rollout_decision(True, {}, None, True) == (
        "hold",
        [
            "missing_guardrail_observation",
            "missing:error_rate",
            "missing:negative_feedback_rate",
            "missing:p95_ms",
            "missing:cost_per_1000",
            "missing:reject_rate",
        ],
    )
