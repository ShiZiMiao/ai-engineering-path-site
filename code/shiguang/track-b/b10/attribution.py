"""b10 指标拆解：描述性归因（比率拆解与乘法树贡献分解）。

合成夹具，不是数据集；不用于业务读数、不进入案例圣经。
本章只做**描述性拆解**：指标变化由哪些分子/分母、分层结构与权重、乘法树因子贡献解释；
不是因果结论（因果推断回链上一章与基础册第 22 章）。
入口先做口径一致与数据质量前置检查，不通过时拒绝拆解。
"""

from __future__ import annotations

from typing import Any

import dashboard
from data import Fixture, denominator_field

ATTRIBUTION_NOTE = "描述性拆解，不是因果；不回答处理是否导致变化"


def _precondition(fixture: Fixture, baseline_days: list[int], compare_days: list[int], version: str) -> list[str]:
    """前置检查：两窗均须在指定口径版本、且不含数据质量标记。"""
    problems: list[str] = []
    for label, days in (("baseline", baseline_days), ("compare", compare_days)):
        if not days:
            problems.append(f"{label}_window_empty")
            continue
        rows = [row for row in fixture.daily if int(row["day"]) in days]
        versions = {str(row["definition_version"]) for row in rows}
        if versions != {version}:
            problems.append(f"{label}_version_mismatch:{sorted(versions)}")
        flags = sorted({str(row["quality_flag"]) for row in rows if row["quality_flag"]})
        if flags:
            problems.append(f"{label}_data_gap:{','.join(flags)}")
    return problems


def _window_stats(fixture: Fixture, days: list[int], version: str = "v1") -> dict[str, Any]:
    """返回该窗口的总体与分群统计（分子、分母、率）；分母按口径版本取（v2 用 eligible_users_strict）。"""
    field = denominator_field(version)
    rows = [row for row in fixture.daily if int(row["day"]) in days]
    segments = sorted({str(row["segment"]) for row in rows})
    per_segment: dict[str, dict[str, float]] = {}
    for segment in segments:
        seg_rows = [row for row in rows if row["segment"] == segment]
        eligible = float(sum(int(row[field]) for row in seg_rows))
        orders = float(sum(int(row["orders"]) for row in seg_rows))
        per_segment[segment] = {
            "eligible": eligible,
            "orders": orders,
            "rate": orders / eligible if eligible else 0.0,
        }
    total_eligible = sum(item["eligible"] for item in per_segment.values())
    total_orders = sum(item["orders"] for item in per_segment.values())
    for item in per_segment.values():
        item["weight"] = item["eligible"] / total_eligible if total_eligible else 0.0
    return {
        "denominator_field": field,
        "eligible": total_eligible,
        "orders": total_orders,
        "rate": total_orders / total_eligible if total_eligible else 0.0,
        "segments": per_segment,
    }


def decompose_ratio_change(
    fixture: Fixture,
    baseline_days: list[int] | None = None,
    compare_days: list[int] | None = None,
    version: str = "v1",
) -> dict[str, Any]:
    """比率指标拆解：分子/分母贡献 + 分层结构与层内率贡献（描述性，不是因果）。"""
    baseline = list(baseline_days) if baseline_days is not None else list(range(1, 8))
    compare = list(compare_days) if compare_days is not None else list(range(8, 15))
    problems = _precondition(fixture, baseline, compare, version)
    if problems:
        return {
            "ok": False,
            "note": ATTRIBUTION_NOTE,
            "reason": "先查口径/数据质量，不拆解",
            "problems": problems,
        }
    first = _window_stats(fixture, baseline, version)
    second = _window_stats(fixture, compare, version)
    delta = second["rate"] - first["rate"]

    # 分子/分母贡献（精确加总等于 delta）。
    numerator_effect = (second["orders"] - first["orders"]) / first["eligible"] if first["eligible"] else 0.0
    denominator_effect = second["rate"] - second["orders"] / first["eligible"] if first["eligible"] else 0.0

    # 分层结构与层内率贡献（精确加总等于 delta）。
    segments = sorted(set(first["segments"]) | set(second["segments"]))
    structure_effect = 0.0
    within_effect = 0.0
    segment_rows: list[dict[str, Any]] = []
    for segment in segments:
        old = first["segments"].get(segment, {"eligible": 0.0, "orders": 0.0, "rate": 0.0, "weight": 0.0})
        new = second["segments"].get(segment, {"eligible": 0.0, "orders": 0.0, "rate": 0.0, "weight": 0.0})
        weight_change = new["weight"] - old["weight"]
        rate_change = new["rate"] - old["rate"]
        structure = weight_change * old["rate"]
        within = new["weight"] * rate_change
        structure_effect += structure
        within_effect += within
        segment_rows.append(
            {
                "segment": segment,
                "baseline_weight": old["weight"],
                "compare_weight": new["weight"],
                "baseline_rate": old["rate"],
                "compare_rate": new["rate"],
                "structure_contribution": structure,
                "within_contribution": within,
            }
        )

    return {
        "ok": True,
        "note": ATTRIBUTION_NOTE,
        "version": version,
        "denominator_field": denominator_field(version),
        "baseline_days": baseline,
        "compare_days": compare,
        "baseline_rate": first["rate"],
        "compare_rate": second["rate"],
        "delta": delta,
        "numerator_contribution": numerator_effect,
        "denominator_contribution": denominator_effect,
        "structure_contribution": structure_effect,
        "within_contribution": within_effect,
        "reconstructed_delta": structure_effect + within_effect,
        "segments": segment_rows,
    }


def _product_window(fixture: Fixture, days: list[int], version: str) -> dict[str, float]:
    rows = [
        row
        for row in fixture.daily
        if int(row["day"]) in days and row["definition_version"] == version and row["quality_flag"] is None
    ]
    traffic = float(sum(int(row[denominator_field(version)]) for row in rows))
    orders = float(sum(int(row["orders"]) for row in rows))
    amount = float(sum(int(row["amount"]) for row in rows))
    conversion_rate = orders / traffic if traffic else 0.0
    aov = amount / orders if orders else 0.0
    return {"traffic": traffic, "conversion_rate": conversion_rate, "aov": aov, "gmv_like": amount}


def decompose_product_change(
    fixture: Fixture,
    baseline_days: list[int] | None = None,
    compare_days: list[int] | None = None,
    version: str = "v1",
) -> dict[str, Any]:
    """乘法树拆解：成交额类 = 流量 × 转化率 × 客单价，逐因子贡献（描述性，不是因果）。"""
    baseline = list(baseline_days) if baseline_days is not None else list(range(1, 8))
    compare = list(compare_days) if compare_days is not None else list(range(8, 15))
    problems = _precondition(fixture, baseline, compare, version)
    if problems:
        return {"ok": False, "note": ATTRIBUTION_NOTE, "reason": "先查口径/数据质量，不拆解", "problems": problems}
    old = _product_window(fixture, baseline, version)
    new = _product_window(fixture, compare, version)
    delta_t = new["traffic"] - old["traffic"]
    delta_c = new["conversion_rate"] - old["conversion_rate"]
    delta_a = new["aov"] - old["aov"]
    traffic_contribution = delta_t * old["conversion_rate"] * old["aov"]
    conversion_contribution = new["traffic"] * delta_c * old["aov"]
    aov_contribution = new["traffic"] * new["conversion_rate"] * delta_a
    total_delta = new["gmv_like"] - old["gmv_like"]
    return {
        "ok": True,
        "note": "指标树为通用教学抽象结构；拆解是描述性拆解，不是因果",
        "version": version,
        "baseline_days": baseline,
        "compare_days": compare,
        "baseline": old,
        "compare": new,
        "delta": total_delta,
        "contributions": {
            "traffic": traffic_contribution,
            "conversion_rate": conversion_contribution,
            "aov": aov_contribution,
        },
        "reconstructed_delta": traffic_contribution + conversion_contribution + aov_contribution,
    }


def prechecks(fixture: Fixture) -> dict[str, Any]:
    """给 CLI/check 用的默认拆解入口：干净窗口可拆解，跨口径/含缺口窗口拒绝。"""
    clean = decompose_ratio_change(fixture)
    broken = decompose_ratio_change(fixture, baseline_days=list(range(1, 8)), compare_days=list(range(15, 22)))
    gap = decompose_ratio_change(fixture, baseline_days=[17], compare_days=list(range(8, 15)))
    return {
        "clean_window": clean,
        "cross_version_refused": broken,
        "gap_window_refused": gap,
        "comparable_days": dashboard.comparable_days(fixture),
    }


__all__ = [
    "ATTRIBUTION_NOTE",
    "decompose_product_change",
    "decompose_ratio_change",
    "prechecks",
]
