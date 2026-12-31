"""b09 实验结果解读：主指标、护栏、分层/辛普森、新奇/首因与决策状态。

合成夹具，不是数据集；不用于业务读数、不进入案例圣经。
决策状态按判定顺序固定 5 个：`invalid_srm`、`guardrail_regression`、`not_significant`、
`significant_below_threshold`、`ship_pending_long_term`；中间三个沿用基础册第 25 章同名，
首尾两个为本章新增；判定顺序：SRM → 护栏 → 不显著 → 低于阈值 → 待长期确认。
第 25 章护栏未模拟时用 `ship_pending_guardrail`、三层全过时用 `ship`；本章护栏已模拟、
长期效应留下一章，故不设 `ship_pending_guardrail`、不输出 `ship`。
护栏事件（negative_feedback）是合成教学字段，不是平台护栏规则或阈值。
"""

from __future__ import annotations

from typing import Any, Sequence

import design
import stats
from data import EARLY_DAYS, GUARDRAIL_FIELD, LATE_DAYS

ALPHA = 0.05
BUSINESS_THRESHOLD = 0.01
GUARDRAIL_MARGIN = 0.005
DECISION_STATES = [
    "invalid_srm",
    "guardrail_regression",
    "not_significant",
    "significant_below_threshold",
    "ship_pending_long_term",
]


def summarize_metric(units: Sequence[dict[str, Any]], field: str = "conversion") -> dict[str, Any]:
    """按 bucket 汇总一个 0/1 指标：两组计数、比例与两比例检验。"""
    control = [int(unit[field]) for unit in units if unit["bucket"] == "control"]
    treatment = [int(unit[field]) for unit in units if unit["bucket"] == "treatment"]
    test = stats.two_proportion_test(
        sum(control),
        len(control),
        sum(treatment),
        len(treatment),
        alpha=ALPHA,
    )
    return {
        "field": field,
        "control_n": len(control),
        "control_success": sum(control),
        "treatment_n": len(treatment),
        "treatment_success": sum(treatment),
        **test,
    }


def stratified_compare(
    units: Sequence[dict[str, Any]],
    key: str = "stratum",
    field: str = "conversion",
) -> dict[str, Any]:
    """分层 vs 合并对照：每层单独比较，再按对照组层占比加权合并，检查方向是否一致。"""
    pooled = summarize_metric(units, field)
    layers: list[dict[str, Any]] = []
    keys = sorted({str(unit[key]) for unit in units})
    weights: dict[str, float] = {}
    control_total = sum(1 for unit in units if unit["bucket"] == "control")
    for layer in keys:
        subset = [unit for unit in units if str(unit[key]) == layer]
        result = summarize_metric(subset, field)
        control_n = sum(1 for unit in subset if unit["bucket"] == "control")
        weights[layer] = control_n / control_total if control_total else 0.0
        layers.append({"layer": layer, **result})
    weighted_diff = sum(weights[layer["layer"]] * float(layer["diff"]) for layer in layers)
    layer_signs = {(float(layer["diff"]) > 0.0) - (float(layer["diff"]) < 0.0) for layer in layers}
    pooled_sign = (float(pooled["diff"]) > 0.0) - (float(pooled["diff"]) < 0.0)
    reversal = pooled_sign != 0 and layer_signs == {pooled_sign * -1} and len(layers) >= 2
    return {
        "key": key,
        "pooled": pooled,
        "layers": layers,
        "layer_weights": weights,
        "weighted_diff": weighted_diff,
        "reversal": reversal,
        "note": "分层与合并方向不一致（辛普森式反转）时先查分层基线、权重与分流，再下结论",
    }


def novelty_windows(
    daily: Sequence[dict[str, Any]],
    early_days: tuple[int, int] = EARLY_DAYS,
    late_days: tuple[int, int] = LATE_DAYS,
) -> dict[str, Any]:
    """新奇/首因时间窗：早期窗口、成熟期窗口与全周期的差值对照。"""
    early = [row for row in daily if early_days[0] <= int(row["day"]) <= early_days[1]]
    late = [row for row in daily if late_days[0] <= int(row["day"]) <= late_days[1]]
    all_rows = list(daily)

    def _diff(rows: Sequence[dict[str, Any]]) -> dict[str, Any]:
        control_n = sum(int(row["n_control"]) for row in rows)
        treatment_n = sum(int(row["n_treatment"]) for row in rows)
        control_rate = sum(float(row["control_rate"]) * int(row["n_control"]) for row in rows) / control_n
        treatment_rate = sum(float(row["treatment_rate"]) * int(row["n_treatment"]) for row in rows) / treatment_n
        return {
            "n_control": control_n,
            "n_treatment": treatment_n,
            "control_rate": control_rate,
            "treatment_rate": treatment_rate,
            "diff": treatment_rate - control_rate,
        }

    return {
        "early_days": list(early_days),
        "late_days": list(late_days),
        "early": _diff(early),
        "late": _diff(late),
        "overall": _diff(all_rows),
        "novelty_warning": (_diff(early)["diff"] - _diff(late)["diff"]) > GUARDRAIL_MARGIN,
        "note": "早期与成熟期差值差异明显时提示新奇/首因效应，不能只看首日/首周或全周期一个数",
    }


def guardrail_check(
    units: Sequence[dict[str, Any]],
    field: str = GUARDRAIL_FIELD,
    margin: float = GUARDRAIL_MARGIN,
) -> dict[str, Any]:
    """护栏对照：处理组护栏事件率高于对照组且超过教学余量，则判护栏退化。"""
    result = summarize_metric(units, field)
    diff = float(result["diff"])
    degraded = diff > margin and float(result["p_value"]) < ALPHA
    return {
        **result,
        "margin": margin,
        "degraded": degraded,
        "field_note": "合成教学字段，不是平台护栏规则或阈值",
        "reason": "处理组护栏事件率显著更高" if degraded else "护栏未触发退化",
    }


def decision_state(
    srm: dict[str, Any],
    guardrail: dict[str, Any],
    main: dict[str, Any],
    threshold: float = BUSINESS_THRESHOLD,
    alpha: float = ALPHA,
) -> dict[str, Any]:
    """按固定顺序判定决策状态：SRM → 护栏 → 不显著 → 低于阈值 → 待长期确认。"""
    if srm.get("status") == "invalid_srm":
        state, reason = "invalid_srm", "分流比例失配，先把分流/埋点/去重查清再看指标"
    elif guardrail.get("degraded"):
        state, reason = "guardrail_regression", "护栏指标退化，主指标再涨也不能直接上线"
    elif float(main["p_value"]) >= alpha or float(main["ci_low"]) <= 0.0:
        state, reason = "not_significant", "未达统计显著，不能当成有效（也不能当无差异）"
    elif float(main["diff"]) < threshold:
        state, reason = "significant_below_threshold", "统计显著但绝对提升低于业务阈值"
    else:
        state, reason = "ship_pending_long_term", "达到暂时可上线条件，长期效应仍待下一章验证"
    return {
        "state": state,
        "reason": reason,
        "order": [
            "invalid_srm",
            "guardrail_regression",
            "not_significant",
            "significant_below_threshold",
            "ship_pending_long_term",
        ],
        "threshold": threshold,
        "alpha": alpha,
        "note": "只输出 5 个固定状态；不输出 ship，不设 ship_pending_guardrail（与基础册第 25 章预演的 ship/ship_pending_guardrail 口径不同）",
    }


def evaluate_experiment(fixture: Any, mismatched_fixture: Any = None) -> dict[str, Any]:
    """在合成实验夹具上做一次完整解读：SRM、主指标、分层、新奇/首因、护栏与决策状态。"""
    units = fixture.units
    control_n = sum(1 for unit in units if unit["bucket"] == "control")
    treatment_n = sum(1 for unit in units if unit["bucket"] == "treatment")
    srm = design.srm_check(control_n, treatment_n)
    main = summarize_metric(units)
    strata = stratified_compare(units, key="stratum")
    segments = stratified_compare(units, key="segment")
    novelty = novelty_windows(fixture.daily)
    guardrail = guardrail_check(units)
    decision = decision_state(srm, guardrail, main)
    result = {
        "srm": srm,
        "main": main,
        "strata": strata,
        "segments": segments,
        "novelty": novelty,
        "guardrail": guardrail,
        "decision": decision,
    }
    if mismatched_fixture is not None:
        bad_units = mismatched_fixture.mismatched_units
        bad_srm = design.srm_check(
            sum(1 for unit in bad_units if unit["bucket"] == "control"),
            sum(1 for unit in bad_units if unit["bucket"] == "treatment"),
        )
        bad_main = summarize_metric(bad_units)
        bad_guardrail = guardrail_check(bad_units)
        result["mismatched"] = {
            "srm": bad_srm,
            "decision": decision_state(bad_srm, bad_guardrail, bad_main),
        }
    clean_units = fixture.clean_units
    clean_main = summarize_metric(clean_units)
    clean_guardrail = guardrail_check(clean_units)
    result["clean_guardrail"] = {
        "guardrail": clean_guardrail,
        "decision": decision_state(srm, clean_guardrail, clean_main),
    }
    return result


__all__ = [
    "ALPHA",
    "BUSINESS_THRESHOLD",
    "DECISION_STATES",
    "GUARDRAIL_MARGIN",
    "decision_state",
    "evaluate_experiment",
    "guardrail_check",
    "novelty_windows",
    "stratified_compare",
    "summarize_metric",
]
