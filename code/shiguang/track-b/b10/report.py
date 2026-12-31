"""b10 实验报告：固定结构的最小实验报告与治理摘要。

合成夹具，不是数据集；不用于业务读数、不进入案例圣经。
决策状态沿用上一章 5 个枚举，不新增、不改名、本章不输出 `ship`；
长期结果放独立字段 `long_term_status`（pending / stable / decayed），与 `decision_state` 并列，不计入 5 个状态。
"""

from __future__ import annotations

from typing import Any

import catalog
import longterm
from data import Fixture

# 与上一章同名、同序；本章不输出 ship。
DECISION_STATES = (
    "invalid_srm",
    "guardrail_regression",
    "not_significant",
    "significant_below_threshold",
    "ship_pending_long_term",
)
LONG_TERM_STATUSES = ("pending", "stable", "decayed")
DECAY_ACTION = "长期衰减，转复核/回退/复盘行动项"


def build_report(fixture: Fixture, experiment_id: str) -> dict[str, Any]:
    """生成一条最小实验报告：问题与假设、设计摘要、指标口径、决策与长期观察、后续行动。"""
    experiment = next(
        (item for item in fixture.experiments if item["experiment_id"] == experiment_id),
        None,
    )
    if experiment is None:
        raise ValueError(f"未登记实验：{experiment_id}")
    state = experiment["decision_state"]
    if state is not None and state not in DECISION_STATES:
        raise ValueError(f"非法决策状态：{state}")
    long_status = experiment["long_term_status"]
    if long_status is not None and long_status not in LONG_TERM_STATUSES:
        raise ValueError(f"非法长期状态：{long_status}")
    window_versions = longterm.window_caliber_versions(fixture, experiment)
    cross_version = len(window_versions) > 1
    primary_version = window_versions[0] if len(window_versions) == 1 else "v1"
    primary = catalog.lookup(fixture, experiment["primary_metric"], primary_version)
    guardrail = catalog.lookup(fixture, experiment["guardrail_metric"], "v1")
    if cross_version:
        caliber_note = f"窗口覆盖口径版本 {'→'.join(window_versions)}，跨口径改版，先按统一口径重算再解读"
    elif not window_versions:
        caliber_note = "窗口口径版本未知，先核对口径卡与日期范围"
    elif window_versions == [primary["version"]]:
        caliber_note = f"窗口口径版本 {primary['version']}，与主指标口径卡版本一致"
    else:
        caliber_note = f"窗口口径版本 {window_versions[0]}，与主指标口径卡版本 {primary['version']} 不一致"
    caliber_consistent = not cross_version and window_versions == [primary["version"]]

    note = None
    if state == "ship_pending_long_term" and long_status == "decayed":
        note = DECAY_ACTION
    followups: list[str] = []
    if state == "ship_pending_long_term" and long_status == "decayed":
        followups.append("长期衰减：转复核/回退/复盘行动项")
    elif state == "ship_pending_long_term" and long_status == "stable":
        followups.append("长期稳定：纳入常设看板与复盘周期")
    elif state == "guardrail_regression":
        followups.append("护栏退化：先查护栏口径与数据质量，不进入上线")
    elif state == "invalid_srm":
        followups.append("分流失配：见上一章 SRM 检查，先修分流再谈指标")
    elif state == "significant_below_threshold":
        followups.append("显著但低于业务阈值：记录结论，不扩大流量")
    elif state == "not_significant":
        followups.append("未显著：不扩大流量，记录结论与限制")
    elif state is None:
        followups.append("实验运行中：补齐设计单与前置检查后再看数")

    return {
        "note": "合成夹具，不是数据集；实验报告只作教学演示，不是平台结论",
        "experiment_id": experiment_id,
        "layer": experiment["layer"],
        "hypothesis": experiment["hypothesis"],
        "design_summary": {
            "start_day": experiment["start_day"],
            "end_day": experiment["end_day"],
            "traffic_share": experiment["traffic_share"],
            "note": "分流哈希、SRM/AA、样本量与统计检验见上一章，本章不重做",
        },
        "metric_calibers": [
            {
                "metric_id": primary["metric_id"],
                "key": primary["key"],
                "version": primary["version"],
                "numerator": primary["numerator"],
                "denominator": primary["denominator"],
                "source": primary["source"],
            },
            {
                "metric_id": guardrail["metric_id"],
                "key": guardrail["key"],
                "version": guardrail["version"],
                "numerator": guardrail["numerator"],
                "denominator": guardrail["denominator"],
                "source": guardrail["source"],
            },
        ],
        "caliber_versions_in_window": window_versions,
        "caliber_cross_version": cross_version,
        "caliber_consistent": caliber_consistent,
        "caliber_note": caliber_note,
        "data_sources": sorted({primary["source"], guardrail["source"]}),
        "prechecks": {
            "srm_aa": "见上一章（分流哈希、SRM/AA）；本报告不复算",
            "sample_size_interval": "见上一章（样本量与功效）与看板 Wilson 区间；本报告不复算",
            "recomputed_here": False,
        },
        "decision_state": state,
        "decision_state_in_enum": state in DECISION_STATES if state is not None else None,
        "emits_ship": state == "ship",
        "long_term_status": long_status,
        "long_term_independent_field": True,
        "long_term_note": note,
        "followups": followups,
        "limitations": [
            "合成教学夹具，不用于业务读数、不进入案例圣经",
            "观察性指标与实验结论只在口径/人群/时间窗一致时对照，不能替代随机实验",
        ],
    }


def decayed_sample(fixture: Fixture) -> dict[str, Any]:
    """固定样例：`ship_pending_long_term` 加 `decayed`，不改 decision_state，只输出长期衰减行动项。"""
    report = build_report(fixture, "XP0001")
    return {
        "experiment_id": report["experiment_id"],
        "decision_state": report["decision_state"],
        "long_term_status": report["long_term_status"],
        "long_term_note": report["long_term_note"],
        "action": DECAY_ACTION,
        "decision_state_unchanged": report["decision_state"] == "ship_pending_long_term",
    }


def build_all_reports(fixture: Fixture) -> list[dict[str, Any]]:
    """给所有有决策状态的实验生成报告（运行中/draft 也输出，但状态为 None）。"""
    reports: list[dict[str, Any]] = []
    for experiment in fixture.experiments:
        if experiment["decision_state"] is None and experiment["status"] != "running":
            continue
        reports.append(build_report(fixture, str(experiment["experiment_id"])))
    return reports


def consistency(fixture: Fixture) -> dict[str, Any]:
    """报告与登记表、长期队列的一致性摘要。"""
    longterm_result = longterm.evaluate_longterm(fixture)
    by_exp = {item["experiment_id"]: item for item in longterm_result["cohorts"]}
    reports = build_all_reports(fixture)
    mismatches: list[dict[str, Any]] = []
    for report in reports:
        exp_id = report["experiment_id"]
        if exp_id in by_exp:
            cohort = by_exp[exp_id]
            if report["long_term_status"] != cohort["status"]:
                mismatches.append(
                    {
                        "experiment_id": exp_id,
                        "report_long_term_status": report["long_term_status"],
                        "cohort_status": cohort["status"],
                    }
                )
    return {
        "reports": len(reports),
        "longterm_mismatches": mismatches,
        "decision_states": list(DECISION_STATES),
        "long_term_statuses": list(LONG_TERM_STATUSES),
        "decayed_sample": decayed_sample(fixture),
    }


__all__ = [
    "DECAY_ACTION",
    "DECISION_STATES",
    "LONG_TERM_STATUSES",
    "build_all_reports",
    "build_report",
    "consistency",
    "decayed_sample",
]
