"""A18 事件埋点契约与校验（离线教学）：事件字典、幂等去重、事件时间/处理时间、PII 拒绝。

契约、事件名与字段都是教学示例，不是平台埋点规范；不调用真实埋点 SDK、不联网。
校验只处理本目录的合成测试夹具（`XE…`），输出可入口径事件与隔离/丢弃记录。
"""

from __future__ import annotations

from typing import Any

CONTRACT_VERSION = "1.0"
WINDOW_SECONDS = 24 * 3600

# 教学事件契约：事件名 → 必填字段（类型）/ 可选字段（类型）；可选字段缺省允许缺省
CONTRACT: dict[str, Any] = {
    "allowed_versions": ["1.0"],
    "window_seconds": WINDOW_SECONDS,
    "events": {
        "draft_created": {
            "required": {
                "event_id": "str",
                "event_name": "str",
                "event_time": "int",
                "processing_time": "int",
                "schema_version": "str",
                "seller_id": "str",
                "draft_id": "str",
            },
            "optional": {
                "channel": "str",
                "seller_segment": "str",
                "request_id": "str",
                "trace_id": "str",
            },
        },
        "draft_decided": {
            "required": {
                "event_id": "str",
                "event_name": "str",
                "event_time": "int",
                "processing_time": "int",
                "schema_version": "str",
                "seller_id": "str",
                "draft_id": "str",
                "decision": "str",
            },
            "optional": {
                "channel": "str",
                "seller_segment": "str",
                "request_id": "str",
                "trace_id": "str",
            },
        },
        "item_published": {
            "required": {
                "event_id": "str",
                "event_name": "str",
                "event_time": "int",
                "processing_time": "int",
                "schema_version": "str",
                "seller_id": "str",
                "draft_id": "str",
                "item_id": "str",
            },
            "optional": {
                "channel": "str",
                "seller_segment": "str",
                "request_id": "str",
                "trace_id": "str",
            },
        },
        "feedback_submitted": {
            "required": {
                "event_id": "str",
                "event_name": "str",
                "event_time": "int",
                "processing_time": "int",
                "schema_version": "str",
                "seller_id": "str",
                "feedback_id": "str",
                "channel": "str",
            },
            "optional": {"seller_segment": "str", "request_id": "str", "trace_id": "str"},
        },
    },
    # 出现即拒收（PII/敏感字段，字段名包含任一子串即命中）
    "forbidden_fields": ["phone", "email", "id_card", "address", "real_name", "ip_address", "client_ip"],
}

DECISION_VALUES = ("accept", "edit", "reject")
REASON_ORDER = (
    "unknown_event",
    "schema_version_unsupported",
    "missing_required_field",
    "field_type_mismatch",
    "forbidden_pii_field",
    "late_outside_window",
    "duplicate_event_id",
)

EXAMPLE_NOTICE = "测试夹具，不是数据集；事件名、字段、窗口与去重口径为教学示例，不是平台埋点规范"


def _type_ok(value: Any, expected: str) -> bool:
    if expected == "str":
        return isinstance(value, str) and bool(value.strip())
    if expected == "int":
        # bool 是 int 子类，这里显式排除
        return type(value) is int
    return True


def forbidden_field_names(event: dict[str, Any], contract: dict[str, Any] | None = None) -> list[str]:
    """返回事件里命中的 PII/敏感字段名（字段名小写包含任一禁用子串）。"""
    spec = contract or CONTRACT
    tokens = spec.get("forbidden_fields", [])
    hits: list[str] = []
    for key in event:
        lowered = str(key).lower()
        if any(token in lowered for token in tokens):
            hits.append(str(key))
    return hits


def validate_event(
    event: dict[str, Any],
    contract: dict[str, Any] | None = None,
    now: int | None = None,
) -> list[str]:
    """按固定顺序返回原因码列表（空列表表示通过）。

    顺序（与 REASON_ORDER 一致，`duplicate_event_id` 由去重阶段追加）：
    `unknown_event` → `schema_version_unsupported` → `missing_required_field` →
    `field_type_mismatch` → `forbidden_pii_field` → `late_outside_window`。
    迟到判定：`processing_time - event_time > window_seconds`，或 `processing_time < event_time`；
    若传入 `now` 且 `event_time > now`，也按 `late_outside_window` 标记（事件时间在未来）。
    """
    spec = contract or CONTRACT
    events_spec = spec.get("events", {})
    reasons: list[str] = []

    name = event.get("event_name")
    if not isinstance(name, str) or name not in events_spec:
        reasons.append("unknown_event")
        return reasons

    version = event.get("schema_version")
    if version not in spec.get("allowed_versions", []):
        reasons.append("schema_version_unsupported")

    entry = events_spec[name]
    required = entry.get("required", {})
    if any(field not in event or event.get(field) is None for field in required):
        reasons.append("missing_required_field")

    type_bad = False
    for field, expected in required.items():
        if field in event and event.get(field) is not None and not _type_ok(event.get(field), expected):
            type_bad = True
            break
    optional = entry.get("optional", {})
    for field, expected in optional.items():
        if field in event and event.get(field) is not None and not _type_ok(event.get(field), expected):
            type_bad = True
            break
    if type_bad:
        reasons.append("field_type_mismatch")

    if forbidden_field_names(event, spec):
        reasons.append("forbidden_pii_field")

    window = spec.get("window_seconds", WINDOW_SECONDS)
    event_time = event.get("event_time")
    processing_time = event.get("processing_time")
    if type(event_time) is int and type(processing_time) is int:
        late = processing_time - event_time > window or processing_time < event_time
        if now is not None and event_time > now:
            late = True
        if late:
            reasons.append("late_outside_window")

    return reasons


def process_events(
    events: list[dict[str, Any]],
    contract: dict[str, Any] | None = None,
    now: int | None = None,
) -> dict[str, Any]:
    """按固定顺序校验、去重并分流：可入看板 / 隔离 / 丢弃（重复只保留首次）。

    - 校验失败（原因码含残留）→ `quarantined`，带 `reasons`；
    - 校验通过但 `event_id` 已出现过 → `dropped`，原因 `duplicate_event_id`；
    - 其余 → `accepted`（按原事件顺序保留）。
    """
    spec = contract or CONTRACT
    accepted: list[dict[str, Any]] = []
    quarantined: list[dict[str, Any]] = []
    dropped: list[dict[str, Any]] = []
    seen_ids: set[Any] = set()
    seen_event_ids: list[str] = []

    for index, event in enumerate(events):
        reasons = validate_event(event, spec, now=now)
        if reasons:
            quarantined.append({"index": index, "event_id": event.get("event_id"), "reasons": reasons})
            continue
        event_id = event.get("event_id")
        if event_id in seen_ids:
            dropped.append(
                {"index": index, "event_id": event_id, "reasons": ["duplicate_event_id"], "first_seen": True}
            )
            continue
        seen_ids.add(event_id)
        seen_event_ids.append(event_id)
        accepted.append(event)

    return {
        "accepted": accepted,
        "quarantined": quarantined,
        "dropped": dropped,
        "counts": {
            "received": len(events),
            "accepted": len(accepted),
            "quarantined": len(quarantined),
            "dropped": len(dropped),
            "unique_event_ids": len(seen_event_ids),
        },
        "contract_version": spec.get("allowed_versions", [CONTRACT_VERSION])[0],
        "example_notice": EXAMPLE_NOTICE,
    }


def contract_events(contract: dict[str, Any] | None = None) -> list[str]:
    """返回契约中的事件名列表（排序稳定）。"""
    spec = contract or CONTRACT
    return sorted(spec.get("events", {}).keys())


def quality_flags(processed: dict[str, Any]) -> dict[str, Any]:
    """数据质量标记：隔离/丢弃计数与原因分布，供看板读法先查数据质量。"""
    reason_counts: dict[str, int] = {}
    for item in processed.get("quarantined", []) + processed.get("dropped", []):
        for reason in item.get("reasons", []):
            reason_counts[reason] = reason_counts.get(reason, 0) + 1
    counts = processed.get("counts", {})
    return {
        "has_quality_issue": bool(processed.get("quarantined") or processed.get("dropped")),
        "quarantined": counts.get("quarantined", 0),
        "dropped": counts.get("dropped", 0),
        "reason_counts": dict(sorted(reason_counts.items())),
        "note": "先看数据质量再看指标：隔离与重复不计入口径",
    }
