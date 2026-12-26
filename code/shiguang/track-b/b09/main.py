"""b09 命令行入口：power / aa / experiment / causal / uplift / check。

合成夹具，不是数据集；不用于业务读数、不进入案例圣经。
退出码：0 成功；1 check 发现失败；2 参数/输入错误。
所有读数以本机复跑为准，正文不预填数字。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

BASE = Path(__file__).resolve().parent
if str(BASE) not in sys.path:
    sys.path.insert(0, str(BASE))

import causal  # noqa: E402
import data  # noqa: E402
import design  # noqa: E402
import experiment  # noqa: E402
import metrics  # noqa: E402
import stats  # noqa: E402
import uplift  # noqa: E402
from data import (  # noqa: E402
    AA_SEED,
    GEN_SEED,
    GUARDRAIL_FIELD,
    PREFIXES,
    REGISTERED_PREFIXES,
    generate,
)

DATA_NOTE = "合成夹具，不是数据集；只作本机复跑，不用于业务读数、不进入案例圣经"


def _write_json(payload: dict[str, Any], path: str | Path) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _emit(payload: dict[str, Any], out: str | None) -> None:
    """始终向终端打印 JSON；指定了 out 时同时写入文件。"""
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    if out:
        _write_json(payload, out)


def cmd_power(args: argparse.Namespace) -> int:
    payload = {
        "note": DATA_NOTE,
        "sample_size_1pp": design.sample_size(base_rate=0.10, mde_abs=0.01),
        "sample_size_2pp": design.sample_size(base_rate=0.10, mde_abs=0.02),
    }
    _emit(payload, args.out)
    return 0


def cmd_aa(args: argparse.Namespace) -> int:
    payload = {
        "note": DATA_NOTE,
        "aa": design.aa_simulation(),
        "seed": AA_SEED,
    }
    _emit(payload, args.out)
    return 0


def cmd_experiment(args: argparse.Namespace) -> int:
    fixture = generate()
    result = experiment.evaluate_experiment(fixture, fixture)
    z_crit = stats.z_for_alpha(experiment.ALPHA)
    payload = {
        "note": DATA_NOTE,
        "seed": GEN_SEED,
        "guardrail_field": GUARDRAIL_FIELD,
        "decision": result["decision"],
        "srm": result["srm"],
        "main": result["main"],
        "strata": result["strata"],
        "segments": result["segments"],
        "novelty": result["novelty"],
        "guardrail": result["guardrail"],
        "mismatched": result["mismatched"],
        "clean_guardrail": result["clean_guardrail"],
        "wilson_main": {
            "control": metrics.wilson_summary(
                result["main"]["control_success"],
                result["main"]["control_n"],
                z_crit,
            ),
            "treatment": metrics.wilson_summary(
                result["main"]["treatment_success"],
                result["main"]["treatment_n"],
                z_crit,
            ),
        },
    }
    _emit(payload, args.out)
    return 0


def cmd_causal(args: argparse.Namespace) -> int:
    fixture = generate()
    payload = {
        "note": DATA_NOTE,
        "seed": GEN_SEED,
        "causal": causal.evaluate_causal(fixture.observational),
    }
    _emit(payload, args.out)
    return 0


def cmd_uplift(args: argparse.Namespace) -> int:
    fixture = generate()
    train = [unit for unit in fixture.units if unit["split"] == "train"]
    evaluate = [unit for unit in fixture.units if unit["split"] == "eval"]
    result = uplift.evaluate_uplift(train, evaluate, n_bins=10)
    payload = {
        "note": DATA_NOTE,
        "seed": GEN_SEED,
        "uplift": result,
    }
    _emit(payload, args.out)
    return 0


def _check_flags(fixture: Any) -> dict[str, bool]:
    units = fixture.units
    second = generate()
    ids = (
        [unit["unit_id"] for unit in units]
        + [row["day_id"] for row in fixture.daily]
        + [row["unit_id"] for row in fixture.observational]
    )
    treatment_n = sum(1 for unit in units if unit["bucket"] == "treatment")
    control_n = sum(1 for unit in units if unit["bucket"] == "control")
    srm_ok = design.srm_check(control_n, treatment_n)
    mismatched_srm = design.srm_check(
        sum(1 for unit in fixture.mismatched_units if unit["bucket"] == "control"),
        sum(1 for unit in fixture.mismatched_units if unit["bucket"] == "treatment"),
    )
    aa = design.aa_simulation(n_per_arm=200, iterations=400)
    sample_1pp = design.sample_size(base_rate=0.10, mde_abs=0.01)
    sample_2pp = design.sample_size(base_rate=0.10, mde_abs=0.02)
    sample_power = design.sample_size(base_rate=0.10, mde_abs=0.02, power=0.9)
    evaluation = experiment.evaluate_experiment(fixture, fixture)
    segments = evaluation["segments"]["layers"]
    control_units = [unit for unit in units if unit["bucket"] == "control"]
    treatment_units = [unit for unit in units if unit["bucket"] == "treatment"]
    dataset_keys = {
        "unit_id",
        "stratum",
        "segment",
        "bucket",
        "day",
        "conversion",
        GUARDRAIL_FIELD,
        "split",
    }
    unit_keys_ok = all(set(unit) == dataset_keys for unit in units)
    causal_result = causal.evaluate_causal(fixture.observational)
    parallel = causal_result["scenarios"].get("parallel", {})
    violation = causal_result["scenarios"].get("violation", {})
    uplift_train = [unit for unit in units if unit["split"] == "train"]
    uplift_eval = [unit for unit in units if unit["split"] == "eval"]
    uplift_result = uplift.evaluate_uplift(uplift_train, uplift_eval, n_bins=10)
    top = uplift_result["summary"]
    bins = uplift_result["bins"]
    high_intent_control = sum(1 for unit in control_units if unit["segment"] == "high_intent") / max(
        len(control_units), 1
    )
    high_intent_treatment = sum(1 for unit in treatment_units if unit["segment"] == "high_intent") / max(
        len(treatment_units), 1
    )
    hash_ids = [unit["unit_id"] for unit in units]
    hash_labels = design.assign_units_hash(hash_ids)
    stratified_labels = design.stratified_random(units, strat_key="stratum", seed=9102)
    high_total = sum(1 for unit in units if unit["stratum"] == "high_base")
    high_treatment = sum(
        1 for unit, label in zip(units, stratified_labels) if unit["stratum"] == "high_base" and label == "treatment"
    )
    checks = {
        "reproducible": units == second.units
        and fixture.daily == second.daily
        and fixture.observational == second.observational,
        "seed_fixed": GEN_SEED == 9101 and fixture.seed == 9101,
        "seed_not_case_bible": GEN_SEED not in (42, 3031, 3032, 3033) and AA_SEED != 42,
        "id_prefix_ok": data.prefixes_ok(ids),
        "prefixes_disjoint": not (set(PREFIXES) & set(REGISTERED_PREFIXES)),
        "not_case_bible_fields": not (
            {key.lower() for key in dataset_keys}
            & {"listing_id", "converted", "user_id", "item_id", "position", "event_id", "ab_seed"}
        ),
        "field_list_fixed": unit_keys_ok,
        "minimal_guardrail_field": GUARDRAIL_FIELD == "negative_feedback",
        "buckets_present": control_n > 0 and treatment_n > 0,
        "srm_normal_ok": srm_ok["status"] == "ok",
        "srm_mismatch_invalid": mismatched_srm["status"] == "invalid_srm",
        "aa_false_positive_in_band": aa["within_band"],
        "sample_size_monotonic": sample_1pp["n_per_arm"] > sample_2pp["n_per_arm"],
        "sample_size_increases_with_power": sample_power["n_per_arm"] > sample_2pp["n_per_arm"],
        "hash_deterministic": hash_labels == design.assign_units_hash(hash_ids),
        "hash_ratio_near_half": abs(sum(1 for label in hash_labels if label == "treatment") / len(units) - 0.5) < 0.05,
        "stratified_keeps_layer_ratio": high_total > 0 and abs(high_treatment / high_total - 0.5) < 0.05,
        "segments_present": bool(segments) and {layer["layer"] for layer in segments} == set(data.SEGMENTS),
        "split_assign_present": all(unit["split"] in ("train", "eval") for unit in units),
        "novelty_windows_present": "early" in evaluation["novelty"]
        and "late" in evaluation["novelty"]
        and len(fixture.daily) == data.N_DAYS,
        "guardrail_degraded": evaluation["guardrail"]["degraded"] is True,
        "clean_guardrail_not_degraded": evaluation["clean_guardrail"]["guardrail"]["degraded"] is False,
        "decision_states_fixed": (
            evaluation["decision"]["state"] in experiment.DECISION_STATES
            and evaluation["mismatched"]["decision"]["state"] == "invalid_srm"
            and evaluation["clean_guardrail"]["decision"]["state"] == "ship_pending_long_term"
        ),
        "decision_states_unique": len(experiment.DECISION_STATES) == 5 and len(set(experiment.DECISION_STATES)) == 5,
        "main_diff_positive": evaluation["main"]["diff"] > 0,
        "did_parallel_closer": abs(parallel["did"]["did"] - causal_result["true_effect"])
        < abs(violation["did"]["did"] - causal_result["true_effect"]),
        "pretrend_warning_only_violation": (
            parallel["pretrend"]["parallel_trend_warning"] is False
            and violation["pretrend"]["parallel_trend_warning"] is True
        ),
        "causal_naive_strata_reversal": parallel.get("naive_strata", {}).get("reversal") is True
        and all(layer["naive_diff"] > 0 for layer in parallel["naive_strata"]["layers"]),
        "uplift_top_bin_higher_than_bottom": top["spread"] is not None and top["spread"] > 0,
        "uplift_top_bin_observed_positive": top["top_observed_uplift"] is not None and top["top_observed_uplift"] > 0,
        "uplift_bins_complete": len(bins) == 10,
        "segments_balanced": abs(high_intent_control - high_intent_treatment) < 0.05,
        "wilson_available": metrics.COMMON_INTERVALS_AVAILABLE is True,
        "no_its_or_ipw_in_main": not hasattr(causal, "its_estimate") and not hasattr(causal, "ipw_ate"),
    }
    return checks


def cmd_check(args: argparse.Namespace) -> int:
    fixture = generate()
    checks = _check_flags(fixture)
    payload = {
        "note": DATA_NOTE,
        "seed": GEN_SEED,
        "aa_seed": AA_SEED,
        "prefixes": PREFIXES,
        "registered_prefixes": REGISTERED_PREFIXES,
        "decision_states": experiment.DECISION_STATES,
        "status": "pass" if all(checks.values()) else "fail",
        "checks": checks,
    }
    _emit(payload, args.out)
    return 0 if payload["status"] == "pass" else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="b09 A/B 实验与因果合成夹具 CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)
    for name, handler, desc in [
        ("power", cmd_power, "样本量与功效"),
        ("aa", cmd_aa, "AA 检验模拟"),
        ("experiment", cmd_experiment, "实验结果解读与决策状态"),
        ("causal", cmd_causal, "DID 与预趋势检查"),
        ("uplift", cmd_uplift, "双模型 uplift 与分位观测增量"),
        ("check", cmd_check, "合成夹具与口径自检"),
    ]:
        sub = subparsers.add_parser(name, help=desc)
        sub.add_argument("--out", default=None, help="写入路径")
        sub.set_defaults(func=handler)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    args.out = getattr(args, "out", None)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
