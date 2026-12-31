"""A18 指标口径与看板汇总（离线教学）：口径卡、漏斗/转化、切片下限、无数据返回 None。

口径是教学示例（分子/分母/窗口/去重/切片下限/版本），不是平台指标定义；读数只描述
构造夹具算术，不证明因果或增长；不引用、不复制公共模块或 A11–A16 的共享实现。
"""

from __future__ import annotations

from typing import Any

import feedback as feedback_mod

MIN_SLICE_DEFAULT = 10
WINDOW_SECONDS_DEFAULT = 7 * 24 * 3600

FUNNEL_SPEC: dict[str, Any] = {
    "metric_id": "publish_funnel",
    "version": "1.0",
    "window_seconds": WINDOW_SECONDS_DEFAULT,
    "min_slice": MIN_SLICE_DEFAULT,
    "steps": [
        {"step": "draft_created", "event": "draft_created", "unit": "draft_id"},
        {"step": "draft_decided", "event": "draft_decided", "unit": "draft_id"},
        {"step": "item_published", "event": "item_published", "unit": "draft_id"},
    ],
}

EXAMPLE_NOTICE = (
    "测试夹具，不是数据集；口径为教学示例参数，不是平台指标定义或 SLO；看板读数是观察性数据，不能证明因果或增长"
)


def rate_of(numerator: int | None, denominator: int | None) -> float | None:
    """比率：任一分母缺失或为 0 时返回 None（不是 0）。"""
    if numerator is None or denominator is None or denominator == 0:
        return None
    return round(numerator / denominator, 4)


def slice_status(count: int, min_slice: int) -> str:
    """切片状态：`ok`（达到下限，可读数）或 `insufficient_slice`（只观察不下结论）。"""
    return "ok" if count >= min_slice else "insufficient_slice"


def definition_cards() -> list[dict[str, Any]]:
    """本章 4 张教学口径卡：分子/分母/窗口/去重/切片下限/版本/不能说明什么。"""
    return [
        {
            "metric": "publish_funnel",
            "definition": "发布漏斗各步的单元数与相对首步的比率",
            "numerator": "该步事件按 unit 去重后的数量",
            "denominator": "首步 draft_created 按 draft_id 去重后的数量",
            "window": "7 天（event_time，起点为 window_start）",
            "dedup": "同一 unit 同一步只计一次",
            "min_slice": MIN_SLICE_DEFAULT,
            "version": "1.0",
        },
        {
            "metric": "decision_rate",
            "definition": "卖家做出决策（accept/edit/reject）的草案占已创建草案的比率",
            "numerator": "draft_decided 的 draft_id 去重数",
            "denominator": "draft_created 的 draft_id 去重数",
            "window": "7 天（event_time，起点为 window_start）",
            "dedup": "按 draft_id 去重，不按事件条数",
            "min_slice": MIN_SLICE_DEFAULT,
            "version": "1.0",
        },
        {
            "metric": "publish_rate",
            "definition": "已发布商品占已创建草案的比率",
            "numerator": "item_published 的 draft_id 去重数",
            "denominator": "draft_created 的 draft_id 去重数",
            "window": "7 天（event_time，起点为 window_start）",
            "dedup": "按 draft_id 去重；与决策率分母一致",
            "min_slice": MIN_SLICE_DEFAULT,
            "version": "1.0",
        },
        {
            "metric": "feedback_closure_rate",
            "definition": "终态反馈占全部反馈的比率",
            "numerator": "status 为 closed/wont_fix/duplicate 的反馈数",
            "denominator": "全部反馈数",
            "window": "不设时间窗（统计全部已收集反馈；created_at 只用于 SLA 超时判断）",
            "dedup": "duplicate 计入终态但保留 merged_into 留痕",
            "min_slice": MIN_SLICE_DEFAULT,
            "version": "1.0",
        },
    ]


def in_window(event: dict[str, Any], start: int | None, window_seconds: int) -> bool:
    """事件是否在口径窗口内：按 event_time 判断（不是 processing_time）。"""
    if start is None:
        return True
    event_time = event.get("event_time")
    if type(event_time) is not int:
        return False
    return start <= event_time <= start + window_seconds


def funnel_metrics(
    events: list[dict[str, Any]],
    spec: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """计算漏斗读数；规格见 FUNNEL_SPEC。

    - 输入应为已通过校验的事件（`tracking.process_events` 的 `accepted`）；本函数不重复校验；
    - 每一步按该步 `unit` 字段去重计数；窗口按 `event_time` 过滤（`spec` 含 `window_start` 时生效）；
    - 比率的分母是首步去重单元数，分母为 0 或缺失返回 `None`（不是 0）；
    - 样本量低于 `min_slice` 时 `slice_status="insufficient_slice"`、`conclusion_allowed=False`。
    """
    active = dict(FUNNEL_SPEC)
    if spec:
        active.update(spec)
    window_seconds = int(active.get("window_seconds", WINDOW_SECONDS_DEFAULT))
    start = active.get("window_start")
    min_slice = int(active.get("min_slice", MIN_SLICE_DEFAULT))
    steps = active.get("steps", [])

    filtered = [event for event in events if in_window(event, start, window_seconds)]

    step_results: list[dict[str, Any]] = []
    first_count: int | None = None
    for index, step in enumerate(steps):
        event_name = step["event"]
        unit = step["unit"]
        units = {
            event.get(unit)
            for event in filtered
            if event.get("event_name") == event_name and isinstance(event.get(unit), str) and event.get(unit)
        }
        count = len(units)
        if index == 0:
            first_count = count
        step_results.append(
            {
                "step": step["step"],
                "event": event_name,
                "unit": unit,
                "count": count,
                "rate_from_first": 1.0 if index == 0 and count else rate_of(count, first_count),
                "denominator": first_count if index > 0 else None,
            }
        )

    denominator = first_count
    status = slice_status(denominator or 0, min_slice)
    return {
        "metric_id": active.get("metric_id", "publish_funnel"),
        "version": active.get("version", "1.0"),
        "window_start": start,
        "window_seconds": window_seconds,
        "window_end": (start + window_seconds) if start is not None else None,
        "min_slice": min_slice,
        "events_in_window": len(filtered),
        "events_outside_window": len(events) - len(filtered),
        "denominator": denominator,
        "steps": step_results,
        "slice_status": status,
        "conclusion_allowed": status == "ok",
        "data_sufficient": denominator is not None and denominator > 0,
        "note": "切片不足只观察不下结论；无数据时比率返回 None 而非 0；看板是观察性数据，不等于因果",
        "example_notice": EXAMPLE_NOTICE,
    }


def metric_card_map() -> dict[str, dict[str, Any]]:
    """按指标名返回口径卡字典（供汇总与测试查找）。"""
    return {card["metric"]: card for card in definition_cards()}


def summarize_metrics(
    events: list[dict[str, Any]],
    feedback_records: list[dict[str, Any]] | None = None,
    spec: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """汇总：漏斗（含决策率/发布率）+ 反馈闭环口径 + 数据质量提示；不证明因果。"""
    funnel = funnel_metrics(events, spec)
    cards = definition_cards()
    closure = feedback_mod.closure_summary(feedback_records or [])
    return {
        "cards": cards,
        "funnel": funnel,
        "rates": {
            "decision_rate": funnel["steps"][1]["rate_from_first"] if len(funnel["steps"]) > 1 else None,
            "publish_rate": funnel["steps"][2]["rate_from_first"] if len(funnel["steps"]) > 2 else None,
        },
        "feedback": {
            "total": closure["total"],
            "closure_rate": closure["closure_rate"],
            "unclosed_ids": closure["unclosed_ids"],
            "overdue_open": closure["overdue_open"],
        },
        "notes": [
            "先查数据质量与口径，再看读数；无数据返回 None 而非 0",
            "切片不足只观察不下结论；口径变更不可直接同比",
            "看板读数是观察性数据，不等于因果（回链基础册第 25 章与 B9/B10）",
        ],
        "example_notice": EXAMPLE_NOTICE,
    }
