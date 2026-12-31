"""b10 软件测试：合成指标夹具、口径与指标树、看板、描述性拆解、长期观察、治理与报告。

夹具是运行时生成的合成夹具，不是数据集；不用于业务读数、不进入案例圣经。
测试只验证链路、确定性与规则边界，不对平台指标或业务效果下结论。
"""

from __future__ import annotations

import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
if str(BASE) not in sys.path:
    sys.path.insert(0, str(BASE))

import attribution  # noqa: E402
import catalog  # noqa: E402
import dashboard  # noqa: E402
import data  # noqa: E402
import governance  # noqa: E402
import longterm  # noqa: E402
import main as b10_main  # noqa: E402
import metrics  # noqa: E402
import report  # noqa: E402

REGISTERED_SEEDS = (42, 2029, 2032, 2033, 2034, 2035, 2201, 3031, 3032, 3033, 9101, 9121)


def test_data_reproducible_and_seed_fixed():
    first = data.generate()
    second = data.generate()
    assert first.definitions == second.definitions
    assert first.daily == second.daily
    assert first.longterm == second.longterm
    assert first.experiments == second.experiments
    assert data.GEN_SEED == 10101
    assert first.seed == 10101
    assert data.GEN_SEED not in REGISTERED_SEEDS
    assert data.DATA_NOTE.startswith("合成夹具，不是数据集")


def test_prefixes_exact_and_disjoint():
    fixture = data.generate()
    tokens = {data.leading_token(value) for value in data.all_ids(fixture)}
    assert tokens == {"XM", "XD", "XH", "XP"}
    assert set(data.PREFIXES) == {"XM", "XD", "XH", "XP"}
    assert not (set(data.PREFIXES) & set(data.REGISTERED_PREFIXES))
    assert data.prefixes_ok(data.all_ids(fixture))
    assert "XU" in data.REGISTERED_PREFIXES and "XR" in data.REGISTERED_PREFIXES and "XO" in data.REGISTERED_PREFIXES


def test_definition_keys_and_catalog_valid():
    fixture = data.generate()
    result = catalog.validate_catalog(fixture)
    assert result["ok"] is True
    assert result["issues"] == {}
    assert result["checked"] == len(fixture.definitions)
    for item in fixture.definitions:
        assert set(item) == {
            "metric_id",
            "key",
            "name",
            "kind",
            "unit",
            "numerator",
            "denominator",
            "window_days",
            "dedup_rule",
            "attribution_window_days",
            "filter_rule",
            "source",
            "version",
            "owner",
            "change_note",
        }
        assert catalog.validate_definition(item) == []


def test_definition_validation_catches_errors():
    fixture = data.generate()
    base = dict(catalog.lookup(fixture, "conversion_rate", "v1"))
    missing_denominator = dict(base, denominator=None)
    assert "rate_requires_denominator" in catalog.validate_definition(missing_denominator)
    bad_window = dict(base, window_days=0)
    assert "window_days_invalid" in catalog.validate_definition(bad_window)
    bad_dedup = dict(base, dedup_rule="ip")
    assert "dedup_rule_invalid" in catalog.validate_definition(bad_dedup)
    bad_attr = dict(base, attribution_window_days=-1)
    assert "attribution_window_invalid" in catalog.validate_definition(bad_attr)
    missing_field = dict(base)
    missing_field.pop("owner")
    assert "missing:owner" in catalog.validate_definition(missing_field)


def test_metric_tree_consistent():
    fixture = data.generate()
    tree = catalog.tree_check(fixture)
    assert tree["consistent"] is True
    assert tree["product_of_factors"] > 0
    assert abs(tree["product_of_factors"] - tree["reported_gmv"]) <= tree["tolerance"]
    assert tree["factors"]["traffic"] > 0
    assert 0 < tree["factors"]["conversion_rate"] < 1
    assert tree["factors"]["aov"] > 0
    v2_tree = catalog.tree_check(fixture, version="v2", days=range(15, 22))
    assert v2_tree["consistent"] is True
    v1_rows = [
        row
        for row in fixture.daily
        if 1 <= row["day"] <= 7 and row["definition_version"] == "v1" and row["quality_flag"] is None
    ]
    assert tree["factors"]["traffic"] == float(sum(row["eligible_users"] for row in v1_rows))
    v2_rows = [
        row
        for row in fixture.daily
        if 15 <= row["day"] <= 21 and row["definition_version"] == "v2" and row["quality_flag"] is None
    ]
    assert v2_tree["factors"]["traffic"] == float(sum(row["eligible_users_strict"] for row in v2_rows))


def test_guardrail_binding():
    fixture = data.generate()
    binding = catalog.guardrail_binding(fixture)
    assert binding["metric_id"] == "XM0005"
    assert binding["key"] == catalog.GUARDRAIL_KEY
    assert binding["bound_to"] == "orders"
    assert 0 <= binding["rate"] <= 1
    assert binding["over_threshold"] == (binding["rate"] > binding["teaching_threshold"])
    assert "不是平台护栏规则或阈值" in binding["note"]


def test_dashboard_marks_quality_and_version():
    fixture = data.generate()
    board = dashboard.summarize(fixture)
    assert board["days"] == data.N_DAYS
    status_by_day = {item["day"]: item["status"] for item in board["daily"]}
    assert status_by_day[data.CHANGE_DAY] == "not_comparable"
    assert sorted(day for day, status in status_by_day.items() if status == "data_gap") == sorted(data.QUALITY_FLAGS)
    shift_days = sorted({item["day"] for item in board["anomalies"] if item["marker"] == "denominator_shift"})
    assert shift_days == [8]
    assert all(day not in data.QUALITY_FLAGS for day in shift_days)
    v2_day = next(item for item in board["daily"] if item["day"] == data.CHANGE_DAY + 1)
    assert v2_day["definition_version"] == "v2"
    assert v2_day["denominator_field"] == "eligible_users_strict"
    v1_day = next(item for item in board["daily"] if item["day"] == 1)
    assert v1_day["denominator_field"] == "eligible_users"
    v2_rows = [row for row in fixture.daily if row["day"] == data.CHANGE_DAY + 1]
    expected_v2 = sum(int(row["eligible_users_strict"]) for row in v2_rows)
    assert v2_day["denominator"] == expected_v2
    assert abs(v2_day["conversion_rate"] - v2_day["orders"] / expected_v2) < 1e-12
    assert board["daily_change_allowed"] is False
    pilot = next(item for item in board["slices"] if item["segment"] == "pilot")
    assert pilot["small_slice"] is True
    assert pilot["eligible_users"] < data.MIN_SLICE_N
    first = board["daily"][0]
    assert first["wilson_low"] is not None and first["wilson_low"] <= first["conversion_rate"] <= first["wilson_high"]


def test_wilson_uses_common_package():
    assert metrics.COMMON_INTERVALS_AVAILABLE is True
    low, high = metrics.wilson_interval(30, 100, 1.96)
    assert 0.0 <= low < 0.30 < high <= 1.0
    summary = metrics.wilson_summary(30, 100)
    assert summary["n"] == 100 and summary["successes"] == 30
    assert summary["wilson_low"] == low and summary["wilson_high"] == high


def test_attribution_ratio_decomposition_exact():
    fixture = data.generate()
    clean = attribution.decompose_ratio_change(fixture)
    assert clean["ok"] is True
    assert clean["version"] == "v1"
    assert clean["denominator_field"] == "eligible_users"
    assert abs(clean["numerator_contribution"] + clean["denominator_contribution"] - clean["delta"]) < 1e-9
    assert abs(clean["reconstructed_delta"] - clean["delta"]) < 1e-9
    assert abs(clean["structure_contribution"] + clean["within_contribution"] - clean["delta"]) < 1e-9
    assert "描述性拆解，不是因果" in clean["note"]
    assert {row["segment"] for row in clean["segments"]} == set(data.SEGMENTS)
    v2_clean = attribution.decompose_ratio_change(fixture, baseline_days=[15, 16], compare_days=[20, 21], version="v2")
    assert v2_clean["ok"] is True
    assert v2_clean["denominator_field"] == "eligible_users_strict"
    assert abs(v2_clean["numerator_contribution"] + v2_clean["denominator_contribution"] - v2_clean["delta"]) < 1e-9
    assert abs(v2_clean["structure_contribution"] + v2_clean["within_contribution"] - v2_clean["delta"]) < 1e-9


def test_attribution_refuses_unreliable_windows():
    fixture = data.generate()
    cross_version = attribution.decompose_ratio_change(
        fixture, baseline_days=list(range(1, 8)), compare_days=list(range(15, 22))
    )
    assert cross_version["ok"] is False
    assert cross_version["reason"] == "先查口径/数据质量，不拆解"
    gap = attribution.decompose_ratio_change(fixture, baseline_days=[17], compare_days=list(range(8, 15)))
    assert gap["ok"] is False
    assert any("data_gap" in problem for problem in gap["problems"])
    empty = attribution.decompose_ratio_change(fixture, baseline_days=[], compare_days=[1, 2])
    assert empty["ok"] is False
    assert any("window_empty" in problem for problem in empty["problems"])


def test_attribution_product_decomposition_exact():
    fixture = data.generate()
    result = attribution.decompose_product_change(fixture)
    assert result["ok"] is True
    assert set(result["contributions"]) == {"traffic", "conversion_rate", "aov"}
    assert abs(result["reconstructed_delta"] - result["delta"]) <= max(1.0, 0.01 * abs(result["delta"]))
    assert "不是因果" in result["note"] and "描述性" in result["note"]
    v2_result = attribution.decompose_product_change(
        fixture, baseline_days=[15, 16], compare_days=[20, 21], version="v2"
    )
    assert v2_result["ok"] is True
    assert v2_result["baseline"]["traffic"] == float(
        sum(
            row["eligible_users_strict"]
            for row in fixture.daily
            if row["day"] in (15, 16) and row["definition_version"] == "v2" and row["quality_flag"] is None
        )
    )


def test_longterm_statuses_and_holdout():
    fixture = data.generate()
    result = longterm.evaluate_longterm(fixture)
    cohorts = {item["cohort_id"]: item for item in result["cohorts"]}
    assert cohorts["XH0001"]["status"] == "decayed"
    assert cohorts["XH0002"]["status"] == "stable"
    assert cohorts["XH0003"]["status"] == "pending"
    assert cohorts["XH0001"]["drop_from_peak"] > data.DECAY_THRESHOLD
    assert cohorts["XH0002"]["drop_from_peak"] <= data.DECAY_THRESHOLD
    for item in result["cohorts"]:
        assert item["holdout_present"] is True
        assert len(item["weekly"]) == item["weeks_observed"]
        assert item["cumulative_lift"] == sum(item["lifts"])
    decayed = [item for item in result["cohorts"] if item["status"] == "decayed"]
    assert all(item["cumulative_lift"] is not None for item in decayed)


def test_longterm_action_only_for_pending_ship_decayed():
    fixture = data.generate()
    result = longterm.evaluate_longterm(fixture)
    cohorts = {item["cohort_id"]: item for item in result["cohorts"]}
    assert cohorts["XH0001"]["decay_action"] == "长期衰减，转复核/回退/复盘行动项"
    assert cohorts["XH0004"]["status"] == "decayed"
    assert cohorts["XH0004"]["decay_action"] is None
    assert cohorts["XH0002"]["decay_action"] is None


def test_observation_vs_experiment_directions():
    fixture = data.generate()
    result = longterm.evaluate_longterm(fixture)
    cases = {item["experiment_id"]: item for item in result["observation_vs_experiment"]["cases"]}
    # XP0001/XP0002 窗口跨口径改版（第 15 天），标不可比；XP0005 在 v1 内可比且一致；XP0008 不一致。
    assert cases["XP0001"]["comparability"] == "not_comparable"
    assert cases["XP0001"]["direction"] == "unavailable"
    assert cases["XP0001"]["caliber_versions_in_window"] == ["v1", "v2"]
    assert cases["XP0002"]["comparability"] == "not_comparable"
    assert cases["XP0002"]["direction"] == "unavailable"
    assert cases["XP0005"]["comparability"] == "comparable"
    assert cases["XP0005"]["direction"] == "consistent"
    assert cases["XP0008"]["direction"] == "inconsistent"
    assert cases["XP0007"]["comparability"] == "not_comparable"
    assert cases["XP0006"]["comparability"] == "not_comparable"
    assert cases["XP0003"]["comparability"] == "not_comparable"
    assert "不能替代随机实验" in result["observation_vs_experiment"]["note"]
    assert all("caliber_versions_in_window" in item for item in result["observation_vs_experiment"]["cases"])


def test_governance_checks():
    fixture = data.generate()
    result = governance.check_registry(fixture)
    assert result["ok"] is False
    assert result["orthogonal_layers"] is True
    assert any(set(item["experiments"]) == {"XP0001", "XP0002"} for item in result["conflicts"])
    assert any(item["layer"] == "L1_homepage" and item["traffic_share_sum"] > 1.0 for item in result["quota_exceeded"])
    assert any(item["experiment_id"] == "XP0007" for item in result["invalid_transitions"])
    assert "XP0006" in result["missing_reports"]
    assert "XP0007" in result["overdue_unarchived"]
    assert any(
        item["experiment_id"] == "XP0001"
        and item["action"] == "长期衰减，转复核/回退/复盘行动项"
        and item["decision_state"] == "ship_pending_long_term"
        for item in result["long_term_actions"]
    )
    assert "分流/检验见上一章" in result["note"]
    summary = governance.registry_summary(fixture)
    assert len(summary) == len(fixture.experiments)
    assert all("decision_state" in row and "long_term_status" in row for row in summary)
    xp0001 = next(row for row in summary if row["experiment_id"] == "XP0001")
    assert xp0001["long_term_action"] == "长期衰减，转复核/回退/复盘行动项"
    assert xp0001["decision_state"] == "ship_pending_long_term"


def test_lifecycle_transitions():
    assert "running" in governance.ALLOWED_TRANSITIONS["draft"]
    assert "readout" in governance.ALLOWED_TRANSITIONS["running"]
    assert "archived" in governance.ALLOWED_TRANSITIONS["readout"]
    assert governance.ALLOWED_TRANSITIONS["archived"] == set()
    assert "running" not in governance.ALLOWED_TRANSITIONS["readout"]


def test_report_decision_states_unchanged_and_no_ship():
    assert list(report.DECISION_STATES) == [
        "invalid_srm",
        "guardrail_regression",
        "not_significant",
        "significant_below_threshold",
        "ship_pending_long_term",
    ]
    assert "ship" not in report.DECISION_STATES
    assert list(report.LONG_TERM_STATUSES) == ["pending", "stable", "decayed"]
    assert report.LONG_TERM_STATUSES is not report.DECISION_STATES
    fixture = data.generate()
    for item in report.build_all_reports(fixture):
        assert item["emits_ship"] is False
        if item["decision_state"] is not None:
            assert item["decision_state"] in report.DECISION_STATES
        assert item["long_term_independent_field"] is True


def test_decayed_sample_keeps_decision_state():
    fixture = data.generate()
    sample = report.decayed_sample(fixture)
    assert sample["experiment_id"] == "XP0001"
    assert sample["decision_state"] == "ship_pending_long_term"
    assert sample["long_term_status"] == "decayed"
    assert sample["decision_state_unchanged"] is True
    assert sample["action"] == "长期衰减，转复核/回退/复盘行动项"
    built = report.build_report(fixture, "XP0001")
    assert built["long_term_note"] == "长期衰减，转复核/回退/复盘行动项"
    assert built["decision_state"] == "ship_pending_long_term"
    assert any("长期衰减" in text for text in built["followups"])


def test_report_rejects_unknown_state():
    fixture = data.generate()
    fixture.experiments[0]["decision_state"] = "ship"
    try:
        report.build_report(fixture, "XP0001")
    except ValueError as exc:
        assert "非法决策状态" in str(exc)
    else:
        raise AssertionError("非法决策状态应报错")


def test_report_consistency_with_registry_and_longterm():
    fixture = data.generate()
    result = report.consistency(fixture)
    assert result["longterm_mismatches"] == []
    assert result["reports"] >= 5
    assert result["decision_states"] == list(report.DECISION_STATES)
    assert result["long_term_statuses"] == list(report.LONG_TERM_STATUSES)


def test_report_fields_and_cross_version_flag():
    fixture = data.generate()
    report_xp1 = report.build_report(fixture, "XP0001")
    for key in (
        "hypothesis",
        "design_summary",
        "prechecks",
        "metric_calibers",
        "decision_state",
        "long_term_status",
        "caliber_versions_in_window",
        "caliber_cross_version",
        "caliber_note",
        "data_sources",
        "followups",
        "limitations",
    ):
        assert key in report_xp1
    assert report_xp1["caliber_versions_in_window"] == ["v1", "v2"]
    assert report_xp1["caliber_cross_version"] is True
    assert "跨口径改版" in report_xp1["caliber_note"]
    assert "synthetic_orders" in report_xp1["data_sources"]
    assert report_xp1["prechecks"]["recomputed_here"] is False
    report_xp5 = report.build_report(fixture, "XP0005")
    assert report_xp5["caliber_versions_in_window"] == ["v1"]
    assert report_xp5["caliber_cross_version"] is False
    assert report_xp5["caliber_consistent"] is True
    assert "与主指标口径卡版本一致" in report_xp5["caliber_note"]
    assert report_xp1["caliber_consistent"] is False


def test_forbidden_docs_wording():
    """描述性拆解必须明确带“描述性”“不是因果”限定，不写成因果结论。"""
    assert "描述性" in attribution.ATTRIBUTION_NOTE and "不是因果" in attribution.ATTRIBUTION_NOTE
    assert "描述性" in attribution.decompose_product_change(data.generate())["note"]


def test_cli_commands_return_zero():
    for command in ("check", "tree", "dashboard", "attribution", "longterm", "governance", "report"):
        args = b10_main.build_parser().parse_args([command])
        assert b10_main.main([command]) in (0,)
        assert args.command == command


def test_check_payload_passes():
    fixture = data.generate()
    checks = b10_main._check_flags(fixture)
    failed = {name: value for name, value in checks.items() if not value}
    assert failed == {}
    assert len(fixture.daily) == data.N_DAYS * len(data.SEGMENTS)


def test_no_network_in_modules():
    assert not hasattr(data, "requests")
    assert not hasattr(report, "requests")
    assert not hasattr(governance, "requests")
