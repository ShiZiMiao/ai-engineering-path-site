"""b10 指标看板：按天/分群汇总、Wilson 区间、切片下限与可比性标记。

合成夹具，不是数据集；不用于业务读数、不进入案例圣经。
口径改版日标 not_comparable、埋点缺失/重复/延迟日标 data_gap；未通过可信度检查不给同比结论。
"""

from __future__ import annotations

from typing import Any

import metrics
from data import MIN_SLICE_N, N_DAYS, Fixture, denominator_field, row_denominator

DENOMINATOR_SHIFT_THRESHOLD = 0.25


def _aggregate(rows: list[dict[str, Any]]) -> dict[str, Any]:
    eligible = sum(int(row["eligible_users"]) for row in rows)
    denominator = sum(row_denominator(row) for row in rows)
    orders = sum(int(row["orders"]) for row in rows)
    used_fields = sorted({denominator_field(str(row["definition_version"])) for row in rows})
    if denominator > 0:
        summary = metrics.wilson_summary(orders, denominator)
    else:
        summary = {"rate": 0.0, "wilson_low": None, "wilson_high": None}
    return {
        "eligible_users": eligible,
        "denominator": denominator,
        "denominator_field": used_fields[0] if len(used_fields) == 1 else "mixed",
        "orders": orders,
        "conversion_rate": summary["rate"],
        "wilson_low": summary["wilson_low"],
        "wilson_high": summary["wilson_high"],
    }


def summarize(fixture: Fixture) -> dict[str, Any]:
    """按天汇总看板并给出可比性标记；不跨口径版本或跨缺口日给同比结论。"""
    rows = fixture.daily
    days = sorted({int(row["day"]) for row in rows})
    daily: list[dict[str, Any]] = []
    anomalies: list[dict[str, Any]] = []
    previous_version: str | None = None
    previous_eligible_by_segment: dict[str, int] = {}
    for day in days:
        day_rows = [row for row in rows if int(row["day"]) == day]
        versions = sorted({str(row["definition_version"]) for row in day_rows})
        flags = sorted({str(row["quality_flag"]) for row in day_rows if row["quality_flag"]})
        version = versions[0] if len(versions) == 1 else "mixed"
        if flags:
            status = "data_gap"
        elif previous_version is not None and version != previous_version:
            status = "not_comparable"
        else:
            status = "ok"
        if status == "not_comparable":
            anomalies.append(
                {
                    "day": day,
                    "marker": "not_comparable",
                    "reason": f"definition_version {previous_version} -> {version}",
                }
            )
        if status == "data_gap":
            anomalies.append({"day": day, "marker": "data_gap", "reason": ",".join(flags)})
        if status == "ok":
            # 只在干净日做分母结构变化检查；缺口/延迟/重复日跳过，避免把埋点问题误报成分母漂移。
            # 分母按当天口径版本取（v2 用 eligible_users_strict）。
            for row in day_rows:
                segment = str(row["segment"])
                previous = previous_eligible_by_segment.get(segment)
                current = int(row_denominator(row))
                if previous is not None and previous > 0:
                    shift = (current - previous) / previous
                    if abs(shift) > DENOMINATOR_SHIFT_THRESHOLD:
                        anomalies.append(
                            {
                                "day": day,
                                "segment": segment,
                                "marker": "denominator_shift",
                                "reason": f"denominator {previous} -> {current}",
                            }
                        )
                previous_eligible_by_segment[segment] = current
        else:
            # 口径切换或数据缺口日打断连续比较，清空上一干净日基线，避免跨版本把口径差误报成分母漂移。
            previous_eligible_by_segment = {}
        daily.append(
            {
                "day": day,
                "definition_version": version,
                "quality_flag": flags[0] if flags else None,
                "status": status,
                **_aggregate(day_rows),
            }
        )
        previous_version = version

    # 分群切片（v1 干净口径窗口），带最小切片样本量标记；不跨口径版本混合。
    segments = sorted({str(row["segment"]) for row in rows})
    slices: list[dict[str, Any]] = []
    for segment in segments:
        segment_rows = [
            row
            for row in rows
            if row["segment"] == segment and row["definition_version"] == "v1" and row["quality_flag"] is None
        ]
        summary = _aggregate(segment_rows)
        slices.append(
            {
                "segment": segment,
                "version": "v1",
                **summary,
                "small_slice": summary["eligible_users"] < MIN_SLICE_N,
            }
        )
    excluded_days = [row["day"] for row in daily if row["status"] != "ok"]
    return {
        "note": "合成夹具，不是数据集；看板只作本机复跑演示",
        "min_slice_n": MIN_SLICE_N,
        "days": N_DAYS,
        "daily": daily,
        "slices": slices,
        "comparable_days": [row["day"] for row in daily if row["status"] == "ok"],
        "excluded_days": excluded_days,
        "anomalies": anomalies,
        "daily_change_allowed": not anomalies and len(excluded_days) == 0,
    }


def comparable_days(fixture: Fixture) -> list[int]:
    """返回可信且口径一致的日列表（供拆解前置检查使用）。"""
    result = summarize(fixture)
    return list(result["comparable_days"])


__all__ = ["DENOMINATOR_SHIFT_THRESHOLD", "comparable_days", "summarize"]
