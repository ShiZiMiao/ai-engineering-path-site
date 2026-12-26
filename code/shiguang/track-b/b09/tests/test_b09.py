"""b09 软件测试：合成实验/观察性夹具、分流/SRM/AA/功效、实验解读与决策状态、DID、双模型 uplift 与边界。

夹具是运行时生成的合成夹具，不是数据集；不用于业务读数、不进入案例圣经。
测试只用小规模验证链路、确定性与规则边界，不对平台实验或业务效果下结论。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
if str(BASE) not in sys.path:
    sys.path.insert(0, str(BASE))

import causal  # noqa: E402
import data  # noqa: E402
import design  # noqa: E402
import experiment  # noqa: E402
import main as b09_main  # noqa: E402
import metrics  # noqa: E402
import stats  # noqa: E402
import uplift  # noqa: E402


def test_data_reproducible_and_seed_fixed():
    first = data.generate()
    second = data.generate()
    assert first.units == second.units
    assert first.clean_units == second.clean_units
    assert first.daily == second.daily
    assert first.observational == second.observational
    assert first.mismatched_units == second.mismatched_units
    assert data.GEN_SEED == 9101
    assert first.seed == 9101
    assert data.AA_SEED == 9121
    assert data.GEN_SEED not in (42, 3031, 3032, 3033)


def test_prefixes_disjoint_and_leading_token():
    fixture = data.generate()
    ids = (
        [unit["unit_id"] for unit in fixture.units]
        + [row["day_id"] for row in fixture.daily]
        + [row["unit_id"] for row in fixture.observational]
    )
    tokens = {data.leading_token(value) for value in ids}
    assert tokens == {"XU", "XR", "XO"}
    assert data.prefixes_ok(ids)
    assert data.leading_token("XU0001") == "XU"
    assert data.leading_token("R0001") == "R"
    assert not (tokens & set(data.REGISTERED_PREFIXES))
    # 不复用案例圣经/第 25 章预演与 P5-B 模拟 A/B 的字段
    assert not ({"listing_id", "converted", "ab_seed", "user_id", "item_id", "position"} & set(fixture.units[0]))


def test_units_fields_and_guardrail_field():
    fixture = data.generate()
    expected = {
        "unit_id",
        "stratum",
        "segment",
        "bucket",
        "day",
        "conversion",
        data.GUARDRAIL_FIELD,
        "split",
    }
    assert all(set(unit) == expected for unit in fixture.units)
    assert all(set(unit) == expected for unit in fixture.clean_units)
    assert data.GUARDRAIL_FIELD == "negative_feedback"
    assert all(unit["bucket"] in ("control", "treatment") for unit in fixture.units)
    assert all(unit["split"] in ("train", "eval") for unit in fixture.units)
    assert {unit["segment"] for unit in fixture.units} == set(data.SEGMENTS)
    assert len(fixture.daily) == data.N_DAYS
    assert len({row["day"] for row in fixture.daily}) == data.N_DAYS


def test_hash_assignment_deterministic_and_stratified_keeps_ratio():
    unit_ids = [f"XU{index:04d}" for index in range(1, 601)]
    first = design.assign_units_hash(unit_ids)
    second = design.assign_units_hash(unit_ids)
    assert first == second
    assert set(first) == {"control", "treatment"}
    for unit_id in unit_ids:
        assert design.assign_bucket(unit_id) == design.assign_bucket(unit_id)
    treatment_ratio = sum(1 for label in first if label == "treatment") / len(first)
    assert 0.4 < treatment_ratio < 0.6
    fixture = data.generate()
    labels = design.stratified_random(fixture.units, strat_key="stratum", seed=9102)
    for stratum in data.STRATA:
        subset = [label for unit, label in zip(fixture.units, labels) if unit["stratum"] == stratum]
        ratio = sum(1 for label in subset if label == "treatment") / len(subset)
        assert abs(ratio - 0.5) < 0.02


def test_srm_check_normal_and_mismatched():
    fixture = data.generate()
    control_n = sum(1 for unit in fixture.units if unit["bucket"] == "control")
    treatment_n = sum(1 for unit in fixture.units if unit["bucket"] == "treatment")
    normal = design.srm_check(control_n, treatment_n)
    assert normal["status"] == "ok"
    assert normal["p_value"] > 0.01
    bad_control = sum(1 for unit in fixture.mismatched_units if unit["bucket"] == "control")
    bad_treatment = sum(1 for unit in fixture.mismatched_units if unit["bucket"] == "treatment")
    mismatched = design.srm_check(bad_control, bad_treatment)
    assert mismatched["status"] == "invalid_srm"
    assert mismatched["p_value"] < 0.001
    empty = design.srm_check(0, 0)
    assert empty["status"] == "skip"
    assert design.srm_check(1200, 1800, expected_ratio=0.5)["status"] == "invalid_srm"


def test_sample_size_monotonic_and_power():
    small_mde = design.sample_size(base_rate=0.10, mde_abs=0.01)
    large_mde = design.sample_size(base_rate=0.10, mde_abs=0.02)
    assert small_mde["n_per_arm"] > large_mde["n_per_arm"]
    assert small_mde["n_per_arm"] == stats.required_sample_size_per_arm(0.10, 0.01)
    higher_power = design.sample_size(base_rate=0.10, mde_abs=0.02, power=0.9)
    assert higher_power["n_per_arm"] > large_mde["n_per_arm"]
    assert 0.5 < large_mde["achieved_power"] < 1.0
    assert [row["mde_abs"] for row in small_mde["mde_sensitivity"]] == [0.005, 0.01, 0.015]
    assert small_mde["n_per_arm"] > small_mde["mde_sensitivity"][2]["n_per_arm"]


def test_aa_simulation_false_positive_near_alpha():
    result = design.aa_simulation(n_per_arm=300, iterations=400, seed=data.AA_SEED)
    assert result["iterations"] == 400
    assert result["seed"] == data.AA_SEED
    assert 0.0 <= result["false_positive_rate"] <= 0.12
    assert result["within_band"] is True
    assert abs(result["mean_diff"]) < 0.06


def test_two_proportion_test_and_wilson():
    result = stats.two_proportion_test(100, 1000, 130, 1000, alpha=0.05)
    assert abs(result["diff"] - 0.03) < 1e-12
    assert result["relative_lift"] is not None and result["relative_lift"] > 0
    assert result["ci_low"] < result["diff"] < result["ci_high"]
    assert result["p_value"] < 0.05
    assert result["z"] > 0
    assert metrics.COMMON_INTERVALS_AVAILABLE is True
    summary = metrics.wilson_summary(30, 100, stats.z_for_alpha(0.05))
    assert 0.0 <= summary["wilson_low"] < summary["rate"] < summary["wilson_high"] <= 1.0
    assert abs(stats.normal_quantile(0.975) - 1.9599639845) < 1e-6
    assert abs(stats.normal_cdf(1.9599639845) - 0.975) < 1e-6


def test_stratified_compare_and_novelty_windows():
    fixture = data.generate()
    strata = experiment.stratified_compare(fixture.units, key="stratum")
    assert strata["reversal"] is False
    assert len(strata["layers"]) == len(data.STRATA)
    assert abs(sum(strata["layer_weights"].values()) - 1.0) < 1e-9
    novelty = experiment.novelty_windows(fixture.daily)
    assert novelty["early"]["diff"] > novelty["late"]["diff"]
    assert novelty["novelty_warning"] is True
    assert len(novelty["early_days"]) == 2 and len(novelty["late_days"]) == 2
    # 构造一个辛普森反转：两层内处理组都更高，但处理组更多落在低基线层
    rows = []
    rows += [
        {
            "bucket": "control",
            "stratum": "low",
            "segment": "core",
            "day": 2,
            "conversion": 1,
            data.GUARDRAIL_FIELD: 0,
            "split": "eval",
        }
        for _ in range(5)
    ]
    rows += [
        {
            "bucket": "control",
            "stratum": "low",
            "segment": "core",
            "day": 2,
            "conversion": 0,
            data.GUARDRAIL_FIELD: 0,
            "split": "eval",
        }
        for _ in range(45)
    ]
    rows += [
        {
            "bucket": "treatment",
            "stratum": "low",
            "segment": "core",
            "day": 2,
            "conversion": 1,
            data.GUARDRAIL_FIELD: 0,
            "split": "eval",
        }
        for _ in range(23)
    ]
    rows += [
        {
            "bucket": "treatment",
            "stratum": "low",
            "segment": "core",
            "day": 2,
            "conversion": 0,
            data.GUARDRAIL_FIELD: 0,
            "split": "eval",
        }
        for _ in range(127)
    ]
    rows += [
        {
            "bucket": "control",
            "stratum": "high",
            "segment": "core",
            "day": 2,
            "conversion": 1,
            data.GUARDRAIL_FIELD: 0,
            "split": "eval",
        }
        for _ in range(120)
    ]
    rows += [
        {
            "bucket": "control",
            "stratum": "high",
            "segment": "core",
            "day": 2,
            "conversion": 0,
            data.GUARDRAIL_FIELD: 0,
            "split": "eval",
        }
        for _ in range(30)
    ]
    rows += [
        {
            "bucket": "treatment",
            "stratum": "high",
            "segment": "core",
            "day": 2,
            "conversion": 1,
            data.GUARDRAIL_FIELD: 0,
            "split": "eval",
        }
        for _ in range(43)
    ]
    rows += [
        {
            "bucket": "treatment",
            "stratum": "high",
            "segment": "core",
            "day": 2,
            "conversion": 0,
            data.GUARDRAIL_FIELD: 0,
            "split": "eval",
        }
        for _ in range(7)
    ]
    reversal = experiment.stratified_compare(rows, key="stratum")
    assert reversal["pooled"]["diff"] < 0.0
    assert all(layer["diff"] > 0.0 for layer in reversal["layers"])
    assert reversal["reversal"] is True
    assert reversal["weighted_diff"] > 0.0


def test_decision_states_fixed_and_order():
    assert experiment.DECISION_STATES == [
        "invalid_srm",
        "guardrail_regression",
        "not_significant",
        "significant_below_threshold",
        "ship_pending_long_term",
    ]
    main_ok = {"diff": 0.05, "p_value": 0.001, "ci_low": 0.03, "ci_high": 0.07}
    main_small = {"diff": 0.005, "p_value": 0.001, "ci_low": 0.002, "ci_high": 0.008}
    main_ns = {"diff": 0.01, "p_value": 0.2, "ci_low": -0.01, "ci_high": 0.03}
    guard_ok = {"degraded": False}
    guard_bad = {"degraded": True}
    srm_ok = {"status": "ok"}
    srm_bad = {"status": "invalid_srm"}
    assert experiment.decision_state(srm_bad, guard_bad, main_ok)["state"] == "invalid_srm"
    assert experiment.decision_state(srm_ok, guard_bad, main_ok)["state"] == "guardrail_regression"
    assert experiment.decision_state(srm_ok, guard_ok, main_ns)["state"] == "not_significant"
    assert experiment.decision_state(srm_ok, guard_ok, main_small)["state"] == "significant_below_threshold"
    assert experiment.decision_state(srm_ok, guard_ok, main_ok)["state"] == "ship_pending_long_term"
    assert all("ship" != state for state in experiment.DECISION_STATES)


def test_experiment_evaluation_and_fixture_constructs():
    fixture = data.generate()
    result = experiment.evaluate_experiment(fixture, fixture)
    assert result["srm"]["status"] == "ok"
    assert result["main"]["diff"] > 0
    assert result["guardrail"]["degraded"] is True
    assert result["guardrail"]["field_note"].startswith("合成教学字段")
    assert result["decision"]["state"] == "guardrail_regression"
    assert result["mismatched"]["decision"]["state"] == "invalid_srm"
    assert result["clean_guardrail"]["guardrail"]["degraded"] is False
    assert result["clean_guardrail"]["decision"]["state"] == "ship_pending_long_term"
    assert result["segments"]["layers"]
    novelty = result["novelty"]
    assert novelty["early"]["diff"] > novelty["overall"]["diff"] > novelty["late"]["diff"]


def test_causal_did_parallel_and_violation():
    fixture = data.generate()
    result = causal.evaluate_causal(fixture.observational)
    parallel = result["scenarios"]["parallel"]
    violation = result["scenarios"]["violation"]
    assert abs(parallel["did"]["did"] - result["true_effect"]) < 0.07
    assert parallel["pretrend"]["parallel_trend_warning"] is False
    assert violation["pretrend"]["parallel_trend_warning"] is True
    assert abs(parallel["did"]["did"] - result["true_effect"]) < abs(violation["did"]["did"] - result["true_effect"])
    # 朴素比较受低基线层更多被处理影响，明显低于 DID
    assert parallel["naive"]["naive_diff"] < parallel["did"]["did"]
    assert "naive_diff" in violation["naive"]
    # 观察性面板的朴素分层对照：合并为负、各层为正（辛普森式反转）
    strata = parallel["naive_strata"]
    assert strata["reversal"] is True
    assert strata["pooled"]["naive_diff"] < 0.0
    assert all(layer["naive_diff"] > 0.0 for layer in strata["layers"])
    assert not hasattr(causal, "its_estimate")
    assert not hasattr(causal, "ipw_ate")


def test_uplift_two_model_and_deciles():
    fixture = data.generate()
    train = [unit for unit in fixture.units if unit["split"] == "train"]
    evaluate = [unit for unit in fixture.units if unit["split"] == "eval"]
    result = uplift.evaluate_uplift(train, evaluate, n_bins=10)
    assert len(result["bins"]) == 10
    assert result["average_effect"] < result["summary"]["top_observed_uplift"]
    assert result["summary"]["top_observed_uplift"] > 0
    assert result["summary"]["spread"] > 0
    assert result["summary"]["bottom_observed_uplift"] < result["summary"]["top_observed_uplift"]
    assert (
        result["segments"]["high_intent"]["mean_predicted_uplift"]
        > result["segments"]["low_intent"]["mean_predicted_uplift"]
    )
    assert "is_high_intent" in result["features"]


def test_cli_check_passes(capsys):
    code = b09_main.main(["check"])
    assert code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["status"] == "pass"
    assert payload["seed"] == 9101
    assert payload["aa_seed"] == 9121
    assert payload["prefixes"] == ["XU", "XR", "XO"]
    assert payload["decision_states"] == experiment.DECISION_STATES
    assert "不是数据集" in payload["note"]


def test_cli_all_subcommands_run(capsys):
    for command in ("power", "aa", "experiment", "causal", "uplift"):
        code = b09_main.main([command])
        assert code == 0
        payload = json.loads(capsys.readouterr().out)
        assert "不是数据集" in payload["note"]
