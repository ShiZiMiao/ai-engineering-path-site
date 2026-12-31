"""b10 合成指标夹具：指标口径、按天/分群指标、长期/holdout 队列与实验登记。

合成夹具，不是数据集；不用于业务读数、不进入案例圣经。
固定内部 `GEN_SEED=10101`；ID 前缀 `XM`/`XD`/`XH`/`XP` 按“开头连续字母”判定，
与已登记前缀及上一章 `XU`/`XR`/`XO` 不重叠；不复用其他章预演/模拟教学集的字段、seed 与读数。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np

GEN_SEED = 10101
DATA_NOTE = "合成夹具，不是数据集；不用于业务读数、不进入案例圣经"
PREFIXES = ["XM", "XD", "XH", "XP"]
REGISTERED_PREFIXES = [
    "R",
    "U",
    "E",
    "F",
    "K",
    "L",
    "S",
    "G",
    "X",
    "IM",
    "C",
    "OC",
    "EV",
    "PR",
    "IP",
    "Q",
    "SM",
    "FAM",
    "RU",
    "RD",
    "RI",
    "RE",
    "RC",
    "XU",
    "XR",
    "XO",
]

N_DAYS = 21
CHANGE_DAY = 15
AS_OF_DAY = 21
OVERDUE_DAYS = 7
MIN_SLICE_N = 200
SEGMENTS = ("new", "returning", "pilot")
SEGMENT_BASE = {
    "new": {"eligible": 1000, "conv": 0.062, "aov": 180.0},
    "returning": {"eligible": 1500, "conv": 0.104, "aov": 230.0},
    "pilot": {"eligible": 8, "conv": 0.080, "aov": 200.0},
}
QUALITY_FLAGS = {17: "tracking_gap", 18: "late_report", 19: "duplicate_events"}
MIN_LONGTERM_WEEKS = 6
DECAY_THRESHOLD = 0.005

# 指标口径定义（教学抽象结构；不是平台指标目录）。
METRIC_DEFINITIONS = [
    {
        "metric_id": "XM0001",
        "key": "traffic",
        "name": "流量类（可转化用户）",
        "kind": "sum",
        "unit": "users",
        "numerator": "eligible_users",
        "denominator": None,
        "window_days": 1,
        "dedup_rule": "user_day",
        "attribution_window_days": 0,
        "filter_rule": "all_eligible",
        "source": "synthetic_events",
        "version": "v1",
        "owner": "growth-teaching",
        "change_note": "教学抽象结构",
    },
    {
        "metric_id": "XM0002",
        "key": "conversion_rate",
        "name": "转化率类",
        "kind": "rate",
        "unit": "ratio",
        "numerator": "orders",
        "denominator": "eligible_users",
        "window_days": 7,
        "dedup_rule": "user",
        "attribution_window_days": 7,
        "filter_rule": "eligible_users",
        "source": "synthetic_orders",
        "version": "v1",
        "owner": "growth-teaching",
        "change_note": "教学抽象结构",
    },
    {
        "metric_id": "XM0003",
        "key": "aov",
        "name": "客单价类",
        "kind": "ratio",
        "unit": "yuan_per_order",
        "numerator": "amount",
        "denominator": "orders",
        "window_days": 7,
        "dedup_rule": "order",
        "attribution_window_days": 7,
        "filter_rule": "paid_orders",
        "source": "synthetic_orders",
        "version": "v1",
        "owner": "growth-teaching",
        "change_note": "教学抽象结构",
    },
    {
        "metric_id": "XM0004",
        "key": "gmv_like",
        "name": "成交额类",
        "kind": "sum",
        "unit": "yuan",
        "numerator": "amount",
        "denominator": None,
        "window_days": 7,
        "dedup_rule": "order",
        "attribution_window_days": 0,
        "filter_rule": "paid_orders",
        "source": "synthetic_orders",
        "version": "v1",
        "owner": "growth-teaching",
        "change_note": "教学抽象结构",
    },
    {
        "metric_id": "XM0005",
        "key": "complaint_rate",
        "name": "投诉率类（护栏指标）",
        "kind": "rate",
        "unit": "ratio",
        "numerator": "complaints",
        "denominator": "orders",
        "window_days": 7,
        "dedup_rule": "order",
        "attribution_window_days": 0,
        "filter_rule": "paid_orders",
        "source": "synthetic_complaints",
        "version": "v1",
        "owner": "trust-teaching",
        "change_note": "教学抽象护栏定义，不是平台护栏规则或阈值",
    },
    {
        "metric_id": "XM0006",
        "key": "conversion_rate",
        "name": "转化率类（严格资格口径）",
        "kind": "rate",
        "unit": "ratio",
        "numerator": "orders",
        "denominator": "eligible_users_strict",
        "window_days": 7,
        "dedup_rule": "user",
        "attribution_window_days": 7,
        "filter_rule": "strict_eligible_users",
        "source": "synthetic_orders",
        "version": "v2",
        "owner": "growth-teaching",
        "change_note": "口径改版：分母换成严格资格口径（排除异常会话）",
    },
]

# 长期观察队列：treated / holdout 的周度转化率（合成教学构造）。
COHORT_PLAN = {
    "XH0001": {
        "experiment_id": "XP0001",
        "treated": [0.150, 0.140, 0.130, 0.120, 0.112, 0.106, 0.104, 0.103],
        "holdout": [0.100] * 8,
        "n": 5000,
    },
    "XH0002": {
        "experiment_id": "XP0002",
        "treated": [0.150, 0.151, 0.150, 0.149, 0.150, 0.149, 0.150, 0.149],
        "holdout": [0.100] * 8,
        "n": 5000,
    },
    "XH0003": {
        "experiment_id": "XP0003",
        "treated": [0.140, 0.138, 0.136],
        "holdout": [0.100] * 3,
        "n": 4000,
    },
    "XH0004": {
        "experiment_id": "XP0005",
        "treated": [0.105, 0.103, 0.101, 0.099, 0.097, 0.096, 0.095, 0.094],
        "holdout": [0.100] * 8,
        "n": 4000,
    },
    "XH0005": {
        "experiment_id": "XP0008",
        "treated": [0.130, 0.120, 0.110, 0.102, 0.098, 0.096, 0.095, 0.094],
        "holdout": [0.100] * 8,
        "n": 4000,
    },
}

# 实验登记表（合成教学登记；不是平台实验记录）。
EXPERIMENTS = [
    {
        "experiment_id": "XP0001",
        "layer": "L1_homepage",
        "hypothesis": "新推荐位提升转化率（合成教学假设）",
        "primary_metric": "conversion_rate",
        "guardrail_metric": "complaint_rate",
        "start_day": 1,
        "end_day": 16,
        "previous_status": "running",
        "status": "readout",
        "traffic_share": 0.65,
        "decision_state": "ship_pending_long_term",
        "long_term_status": "decayed",
        "report_id": "XP0001-report",
        "experiment_lift": 0.04,
    },
    {
        "experiment_id": "XP0002",
        "layer": "L1_homepage",
        "hypothesis": "新版排序模块提升转化率（合成教学假设）",
        "primary_metric": "conversion_rate",
        "guardrail_metric": "complaint_rate",
        "start_day": 10,
        "end_day": 20,
        "previous_status": "running",
        "status": "readout",
        "traffic_share": 0.45,
        "decision_state": "ship_pending_long_term",
        "long_term_status": "stable",
        "report_id": "XP0002-report",
        "experiment_lift": 0.035,
    },
    {
        "experiment_id": "XP0003",
        "layer": "L2_search",
        "hypothesis": "搜索召回扩展提升点击（合成教学假设）",
        "primary_metric": "conversion_rate",
        "guardrail_metric": "complaint_rate",
        "start_day": 5,
        "end_day": 25,
        "previous_status": "draft",
        "status": "running",
        "traffic_share": 0.60,
        "decision_state": None,
        "long_term_status": "pending",
        "report_id": None,
        "experiment_lift": None,
    },
    {
        "experiment_id": "XP0004",
        "layer": "L2_search",
        "hypothesis": "搜索摘要样式调整（合成教学占位，未启动）",
        "primary_metric": "conversion_rate",
        "guardrail_metric": "complaint_rate",
        "start_day": 10,
        "end_day": 30,
        "previous_status": None,
        "status": "draft",
        "traffic_share": 0.50,
        "decision_state": None,
        "long_term_status": None,
        "report_id": None,
        "experiment_lift": None,
    },
    {
        "experiment_id": "XP0005",
        "layer": "L3_ads",
        "hypothesis": "广告出价策略调整（合成教学假设）",
        "primary_metric": "conversion_rate",
        "guardrail_metric": "complaint_rate",
        "start_day": 1,
        "end_day": 3,
        "previous_status": "readout",
        "status": "archived",
        "traffic_share": 0.10,
        "decision_state": "significant_below_threshold",
        "long_term_status": "decayed",
        "report_id": "XP0005-report",
        "experiment_lift": 0.005,
    },
    {
        "experiment_id": "XP0006",
        "layer": "L3_ads",
        "hypothesis": "广告频控调整（合成教学假设）",
        "primary_metric": "conversion_rate",
        "guardrail_metric": "complaint_rate",
        "start_day": 2,
        "end_day": 14,
        "previous_status": "running",
        "status": "readout",
        "traffic_share": 0.10,
        "decision_state": "guardrail_regression",
        "long_term_status": "stable",
        "report_id": None,
        "experiment_lift": 0.02,
    },
    {
        "experiment_id": "XP0007",
        "layer": "L4_growth",
        "hypothesis": "增长弹窗调整（合成教学假设，分流失配示例）",
        "primary_metric": "conversion_rate",
        "guardrail_metric": "complaint_rate",
        "start_day": 1,
        "end_day": 5,
        "previous_status": "readout",
        "status": "running",
        "traffic_share": 0.10,
        "decision_state": "invalid_srm",
        "long_term_status": "pending",
        "report_id": "XP0007-report",
        "experiment_lift": 0.0,
    },
    {
        "experiment_id": "XP0008",
        "layer": "L4_growth",
        "hypothesis": "增长页文案调整（合成教学假设；观察与实验方向不一致示例）",
        "primary_metric": "conversion_rate",
        "guardrail_metric": "complaint_rate",
        "start_day": 1,
        "end_day": 10,
        "previous_status": "readout",
        "status": "archived",
        "traffic_share": 0.05,
        "decision_state": "not_significant",
        "long_term_status": "decayed",
        "report_id": "XP0008-report",
        "experiment_lift": -0.002,
    },
]


@dataclass
class Fixture:
    definitions: list[dict[str, Any]]
    daily: list[dict[str, Any]]
    longterm: list[dict[str, Any]]
    experiments: list[dict[str, Any]]
    seed: int = GEN_SEED


def leading_token(value: str) -> str:
    """ID 前缀按开头连续字母判定：XM0001 -> XM、XU0001 -> XU。"""
    token = ""
    for char in str(value):
        if char.isalpha():
            token += char
        else:
            break
    return token


def denominator_field(version: str) -> str:
    """口径版本对应的转化率分母字段：v2 用严格资格口径 eligible_users_strict，v1 用 eligible_users。"""
    return "eligible_users_strict" if version == "v2" else "eligible_users"


def row_denominator(row: dict[str, Any]) -> int:
    """按行自身的 definition_version 取分母。"""
    return int(row[denominator_field(str(row["definition_version"]))])


def prefixes_ok(ids: list[str]) -> bool:
    tokens = {leading_token(value) for value in ids}
    return tokens == set(PREFIXES) and not (tokens & set(REGISTERED_PREFIXES))


def _day_params(day: int, segment: str) -> tuple[int, float, float]:
    """按天/分群给基础参数；8–14 天构造结构变化，15 天起换到改版口径窗口。"""
    base = SEGMENT_BASE[segment]
    eligible = float(base["eligible"])
    conv = float(base["conv"])
    aov = float(base["aov"])
    if 8 <= day <= 14:
        if segment == "new":
            eligible *= 1.4
            conv *= 0.70
        elif segment == "returning":
            conv *= 1.06
    elif day >= 15:
        if segment == "new":
            eligible *= 1.5
            conv *= 0.72
        elif segment == "returning":
            conv *= 1.08
    return int(round(eligible)), conv, aov


def _daily_records(seed: int) -> list[dict[str, Any]]:
    rng = np.random.default_rng(seed)
    rows: list[dict[str, Any]] = []
    index = 0
    for day in range(1, N_DAYS + 1):
        flag = QUALITY_FLAGS.get(day)
        version = "v2" if day >= CHANGE_DAY else "v1"
        for segment in SEGMENTS:
            eligible, conv, aov = _day_params(day, segment)
            if flag == "tracking_gap":
                eligible = int(round(eligible * 0.45))
                conv *= 0.60
            elif flag == "late_report":
                conv *= 0.65
            elif flag == "duplicate_events":
                conv = min(1.0, conv * 1.60)
            orders = max(0, int(round(eligible * conv)))
            jitter = float(1.0 + rng.normal(0.0, 0.004))
            amount = max(0, int(round(orders * aov * jitter)))
            complaints = max(0, int(round(orders * 0.025)))
            eligible_strict = int(round(eligible * 0.94))
            index += 1
            rows.append(
                {
                    "record_id": f"XD{index:04d}",
                    "day": day,
                    "segment": segment,
                    "eligible_users": eligible,
                    "eligible_users_strict": eligible_strict,
                    "orders": orders,
                    "amount": amount,
                    "complaints": complaints,
                    "definition_version": version,
                    "quality_flag": flag,
                }
            )
    return rows


def _longterm_rows() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for cohort_id, plan in COHORT_PLAN.items():
        weeks = len(plan["treated"])
        n = int(plan["n"])
        for week in range(1, weeks + 1):
            for group, series in (("treated", plan["treated"]), ("holdout", plan["holdout"])):
                rate = float(series[week - 1])
                rows.append(
                    {
                        "cohort_id": cohort_id,
                        "experiment_id": plan["experiment_id"],
                        "week": week,
                        "group": group,
                        "n": n,
                        "successes": int(round(n * rate)),
                    }
                )
    return rows


def _copy_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [dict(row) for row in rows]


def generate(seed: int = GEN_SEED) -> Fixture:
    """运行时生成合成夹具；同一 seed 两次生成完全一致。"""
    return Fixture(
        definitions=[dict(item) for item in METRIC_DEFINITIONS],
        daily=_daily_records(seed),
        longterm=_longterm_rows(),
        experiments=_copy_rows(EXPERIMENTS),
        seed=seed,
    )


def all_ids(fixture: Fixture) -> list[str]:
    """收集夹具里所有带前缀的 ID（供前缀自检与测试使用）。"""
    ids = [item["metric_id"] for item in fixture.definitions]
    ids += [row["record_id"] for row in fixture.daily]
    ids += [row["cohort_id"] for row in fixture.longterm]
    ids += [row["experiment_id"] for row in fixture.experiments]
    return ids


__all__ = [
    "AS_OF_DAY",
    "CHANGE_DAY",
    "COHORT_PLAN",
    "DATA_NOTE",
    "DECAY_THRESHOLD",
    "EXPERIMENTS",
    "Fixture",
    "GEN_SEED",
    "METRIC_DEFINITIONS",
    "MIN_LONGTERM_WEEKS",
    "MIN_SLICE_N",
    "N_DAYS",
    "OVERDUE_DAYS",
    "PREFIXES",
    "QUALITY_FLAGS",
    "REGISTERED_PREFIXES",
    "SEGMENTS",
    "all_ids",
    "denominator_field",
    "generate",
    "leading_token",
    "prefixes_ok",
    "row_denominator",
]
