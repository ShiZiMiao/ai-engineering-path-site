"""b10 长期观察：累计增量、衰减检测、holdout 对照与观察 vs 实验对照。

合成夹具，不是数据集；不用于业务读数、不进入案例圣经。
只做描述性观察对照；不是因果推断，也不替代随机实验。
"""

from __future__ import annotations

from typing import Any

import metrics
from data import DECAY_THRESHOLD, MIN_LONGTERM_WEEKS, Fixture

LONG_TERM_STATUSES = ("pending", "stable", "decayed")
DECAY_ACTION = "长期衰减，转复核/回退/复盘行动项"


def _cohort_series(fixture: Fixture, cohort_id: str) -> dict[str, Any]:
    rows = [row for row in fixture.longterm if row["cohort_id"] == cohort_id]
    experiment_id = str(rows[0]["experiment_id"]) if rows else None
    weeks = sorted({int(row["week"]) for row in rows})
    weekly: list[dict[str, Any]] = []
    for week in weeks:
        week_rows = [row for row in rows if int(row["week"]) == week]
        treated = next((row for row in week_rows if row["group"] == "treated"), None)
        holdout = next((row for row in week_rows if row["group"] == "holdout"), None)
        treated_rate = treated["successes"] / treated["n"] if treated and treated["n"] else 0.0
        holdout_rate = holdout["successes"] / holdout["n"] if holdout and holdout["n"] else 0.0
        weekly.append(
            {
                "week": week,
                "n_treated": int(treated["n"]) if treated else 0,
                "n_holdout": int(holdout["n"]) if holdout else 0,
                "treated_rate": treated_rate,
                "holdout_rate": holdout_rate,
                "lift": treated_rate - holdout_rate,
                **metrics.wilson_summary(
                    int(treated["successes"]) if treated else 0,
                    int(treated["n"]) if treated else 0,
                ),
            }
        )
    lifts = [item["lift"] for item in weekly]
    return {
        "cohort_id": cohort_id,
        "experiment_id": experiment_id,
        "weeks_observed": len(weeks),
        "weekly": weekly,
        "lifts": lifts,
    }


def classify_long_term(lifts: list[float], weeks_observed: int) -> tuple[str, dict[str, Any]]:
    """按周度差值序列判长期状态：周数不足 pending；峰末差超阈值 decayed；否则 stable。"""
    if weeks_observed < MIN_LONGTERM_WEEKS or not lifts:
        return "pending", {"peak_lift": None, "last_lift": None, "drop_from_peak": None}
    peak = max(lifts)
    last = lifts[-1]
    drop = peak - last
    status = "decayed" if drop > DECAY_THRESHOLD else "stable"
    return status, {"peak_lift": peak, "last_lift": last, "drop_from_peak": drop}


def evaluate_longterm(fixture: Fixture) -> dict[str, Any]:
    """扫描全部长期队列：累计增量、衰减判定、holdout 对照与决策状态对齐。"""
    cohort_ids = sorted({row["cohort_id"] for row in fixture.longterm})
    cohorts: list[dict[str, Any]] = []
    for cohort_id in cohort_ids:
        series = _cohort_series(fixture, cohort_id)
        status, summary = classify_long_term(series["lifts"], series["weeks_observed"])
        n_week = int(series["weekly"][0]["n_treated"]) if series["weekly"] else 0
        cumulative_incremental = sum(series["lifts"]) * n_week
        experiment = next(
            (item for item in fixture.experiments if item["experiment_id"] == series["experiment_id"]),
            None,
        )
        experiment_state = experiment["decision_state"] if experiment else None
        mismatch = experiment is not None and experiment["long_term_status"] != status
        cohorts.append(
            {
                **series,
                "status": status,
                "peak_lift": summary["peak_lift"],
                "last_lift": summary["last_lift"],
                "drop_from_peak": summary["drop_from_peak"],
                "cumulative_lift": sum(series["lifts"]),
                "cumulative_incremental_outcomes": cumulative_incremental,
                "holdout_present": bool(series["weekly"]) and all(item["n_holdout"] > 0 for item in series["weekly"]),
                "experiment_decision_state": experiment_state,
                "experiment_long_term_status": experiment["long_term_status"] if experiment else None,
                "registry_mismatch": mismatch,
                "decay_action": (
                    DECAY_ACTION if status == "decayed" and experiment_state == "ship_pending_long_term" else None
                ),
            }
        )

    # 观察性指标与实验结论对照：方向一致 / 不一致 / 不可比三种情形（教学演示）。
    observation_vs_experiment = _observational_vs_experimental(fixture, cohorts)
    return {
        "note": "合成夹具，不是数据集；长期观察只作本机复跑演示，不是因果推断",
        "cohorts": cohorts,
        "observation_vs_experiment": observation_vs_experiment,
    }


def window_caliber_versions(fixture: Fixture, experiment: dict[str, Any]) -> list[str]:
    """返回实验窗口覆盖的日记录口径版本（按天去重排序）。"""
    start = int(experiment["start_day"])
    end = int(experiment["end_day"])
    versions = {str(row["definition_version"]) for row in fixture.daily if start <= int(row["day"]) <= end}
    return sorted(versions)


def _observational_vs_experimental(fixture: Fixture, cohorts: list[dict[str, Any]]) -> dict[str, Any]:
    """把每周看板观察差值（对照上一周）与实验期结论做方向对照。"""
    by_experiment = {item["experiment_id"]: item for item in cohorts}
    cases: list[dict[str, Any]] = []
    for experiment in fixture.experiments:
        state = experiment["decision_state"]
        versions = window_caliber_versions(fixture, experiment)
        if state in (None, "invalid_srm", "guardrail_regression"):
            cases.append(
                {
                    "experiment_id": experiment["experiment_id"],
                    "decision_state": state,
                    "caliber_versions_in_window": versions,
                    "comparability": "not_comparable",
                    "direction": "unavailable",
                    "reason": "决策状态无效/护栏退化/无结论，不进入方向对照",
                }
            )
            continue
        if len(versions) > 1:
            cases.append(
                {
                    "experiment_id": experiment["experiment_id"],
                    "decision_state": state,
                    "caliber_versions_in_window": versions,
                    "comparability": "not_comparable",
                    "direction": "unavailable",
                    "reason": f"实验窗口跨口径改版（{'→'.join(versions)}），口径版本不一致，先按统一口径重算再对照",
                }
            )
            continue
        cohort = by_experiment.get(experiment["experiment_id"])
        if cohort is None:
            cases.append(
                {
                    "experiment_id": experiment["experiment_id"],
                    "decision_state": state,
                    "caliber_versions_in_window": versions,
                    "comparability": "not_comparable",
                    "direction": "unavailable",
                    "reason": "缺长期队列或 holdout，观察不可比",
                }
            )
            continue
        lift = experiment["experiment_lift"]
        experiment_direction = "positive" if lift and lift > 0 else "non_positive"
        observed_first_lift = cohort["weekly"][0]["lift"] if cohort["weekly"] else 0.0
        observed_direction = "positive" if observed_first_lift > 0 else "non_positive"
        comparable = cohort["holdout_present"] and cohort["weeks_observed"] >= 1
        cases.append(
            {
                "experiment_id": experiment["experiment_id"],
                "decision_state": state,
                "caliber_versions_in_window": versions,
                "experiment_period_direction": experiment_direction,
                "observed_direction": observed_direction,
                "comparability": "comparable" if comparable else "not_comparable",
                "direction": "consistent" if experiment_direction == observed_direction else "inconsistent",
                "reason": "观察性指标与实验期结论只在人群/时间窗/口径一致时对照；方向不替代实验结论",
            }
        )
    return {
        "note": "观察性指标不能替代随机实验；方向不一致时先查口径、人群与时间窗",
        "cases": cases,
    }


__all__ = ["DECAY_ACTION", "LONG_TERM_STATUSES", "classify_long_term", "evaluate_longterm", "window_caliber_versions"]
