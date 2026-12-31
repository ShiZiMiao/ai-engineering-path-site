"""A18 软件测试：事件契约、口径切片、反馈闭环、分阶段灰度与护栏决策、CLI。

所有数据为运行时合成测试夹具，不是平台真实埋点日志/用户反馈/增长读数；不联网、
不调用真实埋点 SDK/分析平台/工单/灰度平台/监控服务，不使用 GPU。这些是软件测试与
离线校验，不是模型评测、增长评估、安全审计或合规结论。
"""

from __future__ import annotations

import json
import random
import sys
from pathlib import Path

import pytest

BASE = Path(__file__).resolve().parents[1]
if str(BASE) not in sys.path:
    sys.path.insert(0, str(BASE))

import data  # noqa: E402
import feedback  # noqa: E402
import main as cli  # noqa: E402
import metrics  # noqa: E402
import rollout  # noqa: E402
import tracking  # noqa: E402

FIXTURES = BASE / "fixtures"


def _event(**overrides):
    base = {
        "event_id": "XE9001",
        "event_name": "draft_created",
        "event_time": 1800000600,
        "processing_time": 1800000610,
        "schema_version": "1.0",
        "seller_id": "XS0001",
        "draft_id": "XD0001",
        "channel": "web",
    }
    base.update(overrides)
    return base


def _feedback(**overrides):
    base = {
        "feedback_id": "XF9001",
        "channel": "free_text",
        "category": "usability",
        "severity": "medium",
        "status": "new",
        "owner": "ops-01",
        "created_at": 1800000000,
    }
    base.update(overrides)
    return base


def test_data_generates_test_fixtures(tmp_path: Path):
    summary = data.generate(tmp_path)
    events = [json.loads(line) for line in (tmp_path / "events.jsonl").read_text(encoding="utf-8").splitlines()]
    records = [json.loads(line) for line in (tmp_path / "feedback.jsonl").read_text(encoding="utf-8").splitlines()]
    exposures = [json.loads(line) for line in (tmp_path / "exposures.jsonl").read_text(encoding="utf-8").splitlines()]
    sellers = json.loads((tmp_path / "sellers.json").read_text(encoding="utf-8"))

    assert len(events) == 94
    assert len(records) == 12
    assert len(sellers) == 60
    assert summary["gen_seed"] == 3081
    assert "split_seed" not in summary
    assert summary["source"] == "synthetic"
    assert summary["license"] == "教学示例"
    assert summary["event_counts"] == {"draft_created": 40, "draft_decided": 30, "item_published": 24}
    assert summary["exposure_count"] == len(exposures)
    assert all(e["event_id"].startswith("XE") for e in events)
    assert all(r["feedback_id"].startswith("XF") for r in records)
    assert all(e["exposure_id"].startswith("XG") for e in exposures)
    # 不登记案例圣经、不用 A17 的 ID 前缀
    for identifier in ("DA", "PA", "BU", "BI", "LE"):
        assert not any(e["event_id"].startswith(identifier) for e in events)
    assert "测试夹具" in summary["note"]
    assert "不进入案例圣经" in summary["note"]


def test_generated_events_pass_contract():
    rng_events = data.generate_events(random.Random(data.GEN_SEED))
    processed = tracking.process_events(rng_events)
    assert processed["counts"]["accepted"] == 94
    assert processed["counts"]["quarantined"] == 0
    assert processed["counts"]["dropped"] == 0
    assert all(e.get("request_id") and e.get("trace_id") for e in rng_events)


def test_validate_event_reason_codes():
    assert tracking.validate_event(_event()) == []
    assert tracking.validate_event(_event(event_name="draft_deleted")) == ["unknown_event"]
    assert tracking.validate_event(_event(schema_version="2.0")) == ["schema_version_unsupported"]
    assert tracking.validate_event(_event(seller_id=None)) == ["missing_required_field"]
    assert tracking.validate_event(_event(event_time="1800000600")) == ["field_type_mismatch"]
    assert tracking.validate_event(_event(seller_phone="000")) == ["forbidden_pii_field"]
    assert tracking.validate_event(_event(request_id=123)) == ["field_type_mismatch"]
    assert tracking.validate_event(_event(request_id="req-a18-0001", trace_id="trace-a18-0001")) == []
    late = _event(processing_time=1800000600 + tracking.WINDOW_SECONDS + 1)
    assert tracking.validate_event(late) == ["late_outside_window"]
    backwards = _event(processing_time=1800000500)
    assert tracking.validate_event(backwards) == ["late_outside_window"]
    assert tracking.validate_event(_event(event_time=1800000600), now=1800000000) == ["late_outside_window"]


def test_validate_event_combined_order():
    event = _event(
        schema_version="2.0",
        seller_id="",
        event_time=True,
        buyer_email="placeholder@example.invalid",
        processing_time=1800000600,
    )
    assert tracking.validate_event(event) == [
        "schema_version_unsupported",
        "field_type_mismatch",
        "forbidden_pii_field",
    ]


def test_process_events_dedup_and_quarantine():
    events = [
        _event(),
        _event(),  # 重复 event_id → dropped
        _event(event_id="XE9002", draft_id="XD0002"),
        _event(event_id="XE9003", seller_phone="x"),  # 隔离
        _event(event_id="XE9004", processing_time=1800000600 + tracking.WINDOW_SECONDS + 10),  # 隔离
    ]
    processed = tracking.process_events(events)
    assert [e["event_id"] for e in processed["accepted"]] == ["XE9001", "XE9002"]
    assert processed["counts"] == {
        "received": 5,
        "accepted": 2,
        "quarantined": 2,
        "dropped": 1,
        "unique_event_ids": 2,
    }
    assert processed["dropped"][0]["reasons"] == ["duplicate_event_id"]
    quality = tracking.quality_flags(processed)
    assert quality["has_quality_issue"] is True
    assert quality["reason_counts"] == {
        "duplicate_event_id": 1,
        "forbidden_pii_field": 1,
        "late_outside_window": 1,
    }


def test_funnel_rates_and_dedup():
    events = [
        _event(event_id="XE9001", draft_id="XD0001"),
        _event(event_id="XE9002", draft_id="XD0001"),
        _event(event_id="XE9003", draft_id="XD0002"),
        _event(event_id="XE9004", event_name="draft_decided", draft_id="XD0001", decision="accept"),
        _event(event_id="XE9005", event_name="item_published", draft_id="XD0001", item_id="XI0001"),
        _event(event_id="XE9006", event_name="item_published", draft_id="XD0002", item_id="XI0002"),
    ]
    result = metrics.funnel_metrics(events, {"min_slice": 2})
    assert result["denominator"] == 2
    counts = {step["step"]: step["count"] for step in result["steps"]}
    assert counts == {"draft_created": 2, "draft_decided": 1, "item_published": 2}
    rates = {step["step"]: step["rate_from_first"] for step in result["steps"]}
    assert rates["draft_created"] == 1.0
    assert rates["draft_decided"] == 0.5
    assert rates["item_published"] == 1.0
    assert result["slice_status"] == "ok"
    assert result["conclusion_allowed"] is True


def test_funnel_gaps_and_none():
    empty = metrics.funnel_metrics([])
    assert empty["denominator"] == 0
    assert empty["steps"][0]["rate_from_first"] is None
    assert empty["steps"][1]["rate_from_first"] is None
    assert empty["slice_status"] == "insufficient_slice"
    assert empty["conclusion_allowed"] is False
    assert metrics.rate_of(1, 0) is None
    assert metrics.rate_of(None, 5) is None
    assert metrics.rate_of(1, 4) == 0.25


def test_funnel_slice_floor_and_window():
    events = [
        _event(event_id="XE9001", draft_id="XD0001", event_time=1800000000),
        _event(event_id="XE9002", draft_id="XD0002", event_time=1800000500),
        _event(event_id="XE9003", draft_id="XD0003", event_time=1800001200),  # 窗口外
    ]
    small = metrics.funnel_metrics(events, {"min_slice": 10, "window_start": 1800000000, "window_seconds": 1000})
    assert small["events_in_window"] == 2
    assert small["events_outside_window"] == 1
    assert small["window_end"] == 1800001000
    assert small["denominator"] == 2
    assert small["slice_status"] == "insufficient_slice"
    assert small["conclusion_allowed"] is False
    ok = metrics.funnel_metrics(events, {"min_slice": 2, "window_start": 1800000000, "window_seconds": 1000})
    assert ok["slice_status"] == "ok"
    no_start = metrics.funnel_metrics(events, {"min_slice": 2})
    assert no_start["window_start"] is None
    assert no_start["events_in_window"] == 3
    assert no_start["events_outside_window"] == 0


def test_definition_cards_and_summary():
    cards = metrics.metric_card_map()
    assert set(cards) == {"publish_funnel", "decision_rate", "publish_rate", "feedback_closure_rate"}
    for card in cards.values():
        for key in ("metric", "definition", "numerator", "denominator", "window", "dedup", "min_slice", "version"):
            assert card.get(key)
    events = data.generate_events(random.Random(data.GEN_SEED))
    records = data.generate_feedback()
    summary = metrics.summarize_metrics(events, records)
    assert summary["funnel"]["denominator"] == 40
    assert summary["rates"]["decision_rate"] == 0.75
    assert summary["rates"]["publish_rate"] == 0.6
    assert summary["feedback"]["total"] == 12
    assert any("不等于因果" in note for note in summary["notes"])


def test_feedback_validate_and_transitions():
    assert feedback.validate_feedback(_feedback()) == []
    assert feedback.validate_feedback(_feedback(channel="chat_bot")) == ["unknown_channel"]
    assert feedback.validate_feedback(_feedback(category="pricing_feedback")) == ["unknown_category"]
    assert feedback.validate_feedback(_feedback(severity="urgent")) == ["unknown_severity"]
    assert feedback.validate_feedback(_feedback(status="pending")) == ["unknown_status"]
    assert feedback.validate_feedback(_feedback(action="auto_fix")) == ["unknown_action"]
    assert feedback.validate_feedback(_feedback(status="wont_fix")) == ["wont_fix_missing_reason"]
    assert feedback.validate_feedback(_feedback(status="duplicate")) == ["duplicate_missing_merged_into"]
    assert feedback.validate_feedback(_feedback(owner="")) == ["missing_field"]
    assert feedback.is_valid_transition("new", "triaged") is True
    assert feedback.is_valid_transition("new", "closed") is False
    assert feedback.is_valid_transition("closed", "new") is False
    assert feedback.is_valid_transition("unknown", "triaged") is False


def test_feedback_closure_summary():
    generated = data.generate_feedback()
    summary = feedback.closure_summary(generated)
    assert summary["total"] == 12
    assert summary["terminal_count"] == 6
    assert summary["closure_rate"] == 0.5
    assert summary["valid"] is True
    assert summary["overdue_open"] == ["XF0005", "XF0006", "XF0007"]
    assert summary["unclosed_ids"] == ["XF0005", "XF0006", "XF0007", "XF0010", "XF0011", "XF0012"]
    assert "XF0010" in summary["unclosed_ids"]  # resolved 仍算未闭环
    assert summary["merged"] == [{"feedback_id": "XF0009", "into": "XF0001", "reason": "教学构造：与 XF0001 重复"}]
    empty = feedback.closure_summary([])
    assert empty["closure_rate"] is None
    assert empty["unclosed_ids"] == []


def test_feedback_merge_issues():
    records = [
        _feedback(feedback_id="XF0001", status="closed"),
        _feedback(feedback_id="XF0002", status="duplicate", merged_into="XF0001", reason="dup"),
        _feedback(feedback_id="XF0003", status="duplicate", merged_into="XF0003", reason="self"),
        _feedback(feedback_id="XF0004", status="duplicate", merged_into="XF9999", reason="missing"),
    ]
    summary = feedback.closure_summary(records)
    assert summary["valid"] is False
    assert summary["merge_issues"] == ["bad_merge_target:XF0003", "bad_merge_target:XF0004"]
    assert len(summary["merged"]) == 1


def test_rollout_bucket_and_exposures():
    assert rollout.bucket_of("a18-v0.2", "XS0001") == rollout.bucket_of("a18-v0.2", "XS0001")
    assert 0 <= rollout.bucket_of("a18-v0.2", "XS0001") < 100
    sellers = data.generate_sellers()
    stage_one = rollout.STAGES[0]
    exposures = rollout.build_exposures(sellers, "a18-v0.2", stage_one, data.BASE_TIME + 80 * 3600)
    summary = rollout.summarize_exposures(exposures, len(sellers))
    assert summary["exposed_unique_sellers"] == len(exposures)
    assert summary["exposure_records"] == len(exposures)
    if exposures:
        assert summary["exposed_share"] == round(len(exposures) / 60, 4)
    else:
        assert summary["exposed_share"] is None
    assert all(e["exposure_id"].startswith("XG") for e in exposures)
    assert all(e["rule"] == "a18:a18-v0.2:stage_1" for e in exposures)
    empty = rollout.summarize_exposures([], 60)
    assert empty["exposed_share"] is None
    assert empty["exposure_records"] == 0


def test_rollout_stage_segment_and_determinism():
    sellers = data.generate_sellers()
    stage_two = rollout.stage_by_name("stage_2")
    assert stage_two == {"stage": "stage_2", "percent": 30, "segment": "new"}
    exposures = rollout.build_exposures(sellers, "a18-v0.2", stage_two, data.BASE_TIME)
    assert all(e["seller_id"] <= "XS0020" for e in exposures)
    assert round(len(exposures) / 60, 4) >= 0.0
    stage_three = rollout.stage_by_name("stage_3")
    full = rollout.build_exposures(sellers, "a18-v0.2", stage_three, data.BASE_TIME)
    assert len(full) == 60
    assert rollout.next_stage_name("stage_1") == "stage_2"
    assert rollout.next_stage_name("stage_3") is None
    assert rollout.stage_by_name("stage_9") is None


def test_rollout_decision_order():
    good_obs = {
        "error_rate": 0.01,
        "negative_feedback_rate": 0.05,
        "p95_ms": 1000,
        "cost_per_1000": 3.0,
        "reject_rate": 0.2,
    }
    assert rollout.rollout_decision(False, good_obs, None, True) == ("hold", ["data_quality_issue"])
    assert rollout.rollout_decision(True, None, None, True) == (
        "hold",
        ["missing_guardrail_observation"] + ["missing:" + key for key in rollout.GUARDRAIL_KEYS],
    )
    bad_threshold = {"error_rate": 0.02, "negative_feedback_rate": "0.10"}
    decision, reasons = rollout.rollout_decision(True, good_obs, bad_threshold, True)
    assert decision == "hold"
    assert reasons[0] == "missing_guardrail_observation"
    assert "missing:negative_feedback_rate" in reasons
    breached = rollout.rollout_decision(True, {**good_obs, "error_rate": 0.05, "p95_ms": 2000}, None, False)
    assert breached == (
        "rollback",
        ["guardrail_breached:error_rate", "guardrail_breached:p95_ms"],
    )
    assert rollout.rollout_decision(True, good_obs, None, False) == (
        "hold",
        ["primary_metric_below_target"],
    )
    assert rollout.rollout_decision(True, good_obs, None, None) == ("hold", ["insufficient_sample"])
    assert rollout.rollout_decision(True, good_obs, None, True) == ("expand", [])


def test_rollout_record_fields():
    stage = rollout.stage_by_name("stage_1")
    record = rollout.rollback_record("rollback", stage, "a18-v0.2", "a18-v0.1", ["guardrail_breached:error_rate"])
    assert record["action"] == "rollback"
    assert record["toggle"] == "off"
    assert record["version_pointer"] == {"active_after": "a18-v0.1", "previous_active": "a18-v0.2"}
    assert record["audit_event"]["action"] == "rollback"
    assert record["audit_event"]["request_id"] and record["audit_event"]["trace_id"]
    assert record["retro_record"]["decision"] == "rollback"
    assert "不实现发布门与哈希链" in record["note"]
    hold = rollout.rollback_record("hold", stage, "a18-v0.2", "a18-v0.1", ["data_quality_issue"])
    assert hold["toggle"] == "unchanged"
    assert hold["version_pointer"]["active_after"] == "a18-v0.2"
    expand = rollout.rollback_record("expand", stage, "a18-v0.2", "a18-v0.1", [])
    assert expand["toggle"] == "on"
    assert expand["decision"] == "expand"


def test_rollout_fixtures():
    ok = cli.evaluate_rollout_fixture(FIXTURES / "rollout_ok.json")
    assert ok["decision"] == "expand"
    assert ok["status"] == "ok"
    breach = cli.evaluate_rollout_fixture(FIXTURES / "rollout_guardrail_breach.json")
    assert breach["decision"] == "rollback"
    assert breach["reasons"] == [
        "guardrail_breached:error_rate",
        "guardrail_breached:negative_feedback_rate",
    ]
    assert breach["status"] == "fail"
    quality = cli.evaluate_rollout_fixture(FIXTURES / "rollout_data_quality_bad.json")
    assert quality["decision"] == "hold"
    assert quality["reasons"] == ["data_quality_issue"]
    bad_threshold = cli.evaluate_rollout_fixture(FIXTURES / "rollout_bad_threshold.json")
    assert bad_threshold["decision"] == "hold"
    assert bad_threshold["reasons"][0] == "missing_guardrail_observation"
    bad_stage = cli.evaluate_rollout_fixture(FIXTURES / "rollout_bad_stage.json")
    assert bad_stage["status"] == "error"
    assert bad_stage["reasons"] == ["unknown_stage"]


def test_cases_fixtures_match():
    payload = json.loads((FIXTURES / "event_cases.json").read_text(encoding="utf-8"))
    for case in payload["cases"]:
        assert tracking.validate_event(case["event"]) == case["expected"], case["name"]
    for case in payload["dedup_cases"]:
        processed = tracking.process_events(case["events"])
        actual = {
            "accepted": processed["counts"]["accepted"],
            "dropped": processed["counts"]["dropped"],
            "dropped_reasons": [r for item in processed["dropped"] for r in item["reasons"]],
        }
        assert actual == case["expected"], case["name"]
    feedback_payload = json.loads((FIXTURES / "feedback_cases.json").read_text(encoding="utf-8"))
    for case in feedback_payload["cases"]:
        assert feedback.validate_feedback(case["record"]) == case["expected_reasons"], case["name"]
    for case in feedback_payload["transitions"]:
        assert feedback.is_valid_transition(case["old"], case["new"]) == case["expected"]


def test_cli_data_run_check_and_exit_codes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    table = {
        "ok": 0,
        "fail": 1,
        "hold": 1,
        "rollback": 1,
        "skip": 1,
        "ok_with_skip": 1,
        "error": 2,
        "unknown": 2,
    }
    for status, code in table.items():
        assert cli.exit_code_for(status) == code

    monkeypatch.setattr(data, "__file__", str(tmp_path / "data.py"))
    monkeypatch.setattr(cli, "DATA", tmp_path / "data")
    monkeypatch.setattr(cli, "OUT", tmp_path / "out")
    assert cli.main(["data"]) == 0
    assert (tmp_path / "data" / "summary.json").exists()
    assert cli.main(["run", "--out", str(tmp_path / "run")]) == 0
    run_summary = json.loads((tmp_path / "run" / "summary.json").read_text(encoding="utf-8"))
    assert run_summary["status"] == "ok"
    assert run_summary["funnel"]["denominator"] == 40
    assert run_summary["funnel"]["window_start"] == data.BASE_TIME
    assert run_summary["funnel"]["events_in_window"] == 94
    assert run_summary["funnel"]["events_outside_window"] == 0
    assert run_summary["rollout"]["decision"] == "expand"
    assert cli.main(["cases"]) == 0
    assert cli.main(["check"]) == 0


def test_cli_defects_and_rollout(tmp_path: Path):
    assert cli.main(["defects", "--out", str(tmp_path / "defects")]) == 1
    summary = json.loads((tmp_path / "defects" / "summary.json").read_text(encoding="utf-8"))
    assert summary["status"] == "fail"
    assert summary["all_blocked_as_expected"] is True
    assert all(case["matched"] for case in summary["cases"].values())

    # 先红：护栏越线夹具 → rollback、退出 1
    assert (
        cli.main(
            [
                "rollout",
                "--fixture",
                str(FIXTURES / "rollout_guardrail_breach.json"),
                "--out",
                str(tmp_path / "rollout"),
            ]
        )
        == 1
    )
    # 改副本后转绿：把越线护栏改回阈值内、并且换用正常项目
    copied = tmp_path / "defects" / "rollout_guardrail_breach.json"
    manifest = json.loads(copied.read_text(encoding="utf-8"))
    manifest["observed"] = {
        "error_rate": 0.01,
        "negative_feedback_rate": 0.05,
        "p95_ms": 1180,
        "cost_per_1000": 3.4,
        "reject_rate": 0.22,
    }
    copied.write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
    assert cli.main(["rollout", "--fixture", str(copied), "--out", str(tmp_path / "rollout")]) == 0
    assert (
        cli.main(["rollout", "--fixture", str(FIXTURES / "rollout_bad_stage.json"), "--out", str(tmp_path / "rollout")])
        == 2
    )
    assert (
        cli.main(
            [
                "rollout",
                "--fixture",
                str(FIXTURES / "rollout_ok.json"),
                "--stage",
                "stage_2",
                "--out",
                str(tmp_path / "rollout"),
            ]
        )
        == 0
    )
    assert (
        cli.main(
            [
                "rollout",
                "--fixture",
                str(FIXTURES / "rollout_ok.json"),
                "--stage",
                "stage_9",
                "--out",
                str(tmp_path / "rollout"),
            ]
        )
        == 2
    )
    assert cli.main(["rollout", "--fixture", str(tmp_path / "missing.json"), "--out", str(tmp_path / "rollout")]) == 2
