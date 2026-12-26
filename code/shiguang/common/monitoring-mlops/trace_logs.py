"""trace：结构化日志字段校验、Trace/Span 树重组、关键路径、Token 与工具调用汇总、首个错误 Span。"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from common import (
    CheckError,
    check,
    is_number,
    is_text,
    load_jsonl,
    parse_utc,
    report,
    require_keys,
    require_section,
    skipped,
)

REQUIRED_CONTRACT_KEYS = [
    "required_fields",
    "nullable_fields",
    "allowed_status",
    "error_status_values",
    "optional_fields",
    "timestamp_format",
    "root_parent_value",
]


def _validate_contract(contract: dict[str, Any]) -> dict[str, Any]:
    section = require_section(contract, "trace")
    require_keys(section, REQUIRED_CONTRACT_KEYS, "trace")
    if section["timestamp_format"] != "iso8601_utc_z":
        raise CheckError(f"契约 trace.timestamp_format 仅支持 iso8601_utc_z：{section['timestamp_format']!r}")
    for key in ("required_fields", "nullable_fields", "allowed_status", "error_status_values", "optional_fields"):
        if not isinstance(section[key], list) or any(not isinstance(item, str) for item in section[key]):
            raise CheckError(f"契约 trace.{key} 必须是字符串列表")
    if not section["required_fields"]:
        raise CheckError("契约 trace.required_fields 不能为空")
    allowed_levels = section.get("allowed_levels")
    if allowed_levels is not None and (
        not isinstance(allowed_levels, list)
        or not allowed_levels
        or any(not isinstance(item, str) for item in allowed_levels)
    ):
        raise CheckError("契约 trace.allowed_levels 若是提供则必须是非空字符串列表")
    return section


def _duration_ms(span: dict[str, Any]) -> float:
    start = parse_utc(span["start_ts"], "start_ts")
    end = parse_utc(span["end_ts"], "end_ts")
    return round((end - start).total_seconds() * 1000.0, 3)


def _is_root(record: dict[str, Any], root_value: Any) -> bool:
    return record["parent_span_id"] is None or record["parent_span_id"] == root_value


def _first_error(records: list[dict[str, Any]], error_values: set[str]) -> dict[str, Any] | None:
    """首个错误 Span：错误状态中自身没有错误子孙的那一个（最早开始的错误发源处）。"""
    errors = [r for r in records if r.get("status") in error_values]
    if not errors:
        return None
    parents = {r["span_id"]: r.get("parent_span_id") for r in records}

    def has_error_descendant(record: dict[str, Any]) -> bool:
        for other in errors:
            cursor = parents.get(other["span_id"])
            while cursor is not None:
                if cursor == record["span_id"]:
                    return True
                cursor = parents.get(cursor)
        return False

    origins = [r for r in errors if not has_error_descendant(r)]
    candidates = origins or errors
    candidates.sort(key=lambda r: (r["start_ts"], r["end_ts"], r["span_id"]))
    first = candidates[0]
    return {
        "span_id": first["span_id"],
        "span_name": first["span_name"],
        "service": first["service"],
        "status": first["status"],
        "error_code": first.get("error_code"),
        "start_ts": first["start_ts"],
        "end_ts": first["end_ts"],
        "duration_ms": _duration_ms(first),
    }


def _reconstruct(
    trace_id: str, records: list[dict[str, Any]], root_value: Any, error_values: set[str]
) -> dict[str, Any]:
    by_id = {r["span_id"]: r for r in records}
    children: dict[str, list[str]] = {span_id: [] for span_id in by_id}
    root = None
    for record in records:
        if _is_root(record, root_value):
            root = record
        else:
            children[record["parent_span_id"]].append(record["span_id"])
    if root is None:  # pragma: no cover - parent_links 已检查
        raise CheckError(f"trace {trace_id} 没有根 Span")
    children_map: dict[str, list[dict[str, Any]]] = {
        sid: sorted((by_id[cid] for cid in cids), key=lambda r: (r["start_ts"], r["end_ts"], r["span_id"]))
        for sid, cids in children.items()
    }
    durations = {sid: _duration_ms(record) for sid, record in by_id.items()}

    def intervals_of(kids: list[dict[str, Any]]) -> list[tuple[datetime, datetime]]:
        return sorted((parse_utc(k["start_ts"], "start_ts"), parse_utc(k["end_ts"], "end_ts")) for k in kids)

    def children_union_ms(span_id: str) -> float:
        """子 Span 时间区间的并集长度：并行重叠的子 Span 只扣一次，避免自耗时被算成负数。"""
        intervals = intervals_of(children_map.get(span_id, []))
        total = 0.0
        current_start: datetime | None = None
        current_end: datetime | None = None
        for start, end in intervals:
            if current_start is None or current_end is None:
                current_start, current_end = start, end
            elif start <= current_end:
                current_end = max(current_end, end)
            else:
                total += (current_end - current_start).total_seconds() * 1000.0
                current_start, current_end = start, end
        if current_start is not None and current_end is not None:
            total += (current_end - current_start).total_seconds() * 1000.0
        return total

    def self_ms(span_id: str) -> float:
        return round(max(0.0, durations[span_id] - children_union_ms(span_id)), 3)

    def overlaps(kids: list[dict[str, Any]]) -> bool:
        spans = intervals_of(kids)
        return any(spans[i][0] < spans[i - 1][1] for i in range(1, len(spans)))

    def critical(span_id: str) -> tuple[float, list[str]]:
        """关键路径：自耗时 + 子 Span 的串行贡献。

        兄弟子 Span 互不重叠（串行）时累加每个子 Span 的关键路径；有重叠（并行）时只取最大的一条。
        根耗时 - 关键路径耗时 = 并行重叠省下的时间 + 未被 Span 覆盖的等待（如排队）。
        """
        own = self_ms(span_id)
        kids = children_map.get(span_id, [])
        if not kids:
            return own, [span_id]
        child_results = [critical(k["span_id"]) for k in kids]
        if overlaps(kids):
            best_index = max(range(len(kids)), key=lambda i: (child_results[i][0], kids[i]["span_id"]))
            return round(own + child_results[best_index][0], 3), [span_id, *child_results[best_index][1]]
        chain = [span_id]
        for _child, (_total, child_chain) in zip(kids, child_results):
            chain.extend(child_chain)
        return round(own + sum(result[0] for result in child_results), 3), chain

    spans = []
    ordered = sorted(records, key=lambda r: (r["start_ts"], r["end_ts"], r["span_id"]))
    for record in ordered:
        spans.append(
            {
                "span_id": record["span_id"],
                "span_name": record["span_name"],
                "service": record["service"],
                "parent_span_id": record["parent_span_id"],
                "duration_ms": durations[record["span_id"]],
                "self_ms": self_ms(record["span_id"]),
                "status": record["status"],
                "error_code": record.get("error_code"),
                "model_tokens": record.get("model_tokens") if is_number(record.get("model_tokens")) else None,
                "tool_name": record.get("tool_name") if is_text(record.get("tool_name")) else None,
            }
        )
    tokens = sum(int(r["model_tokens"]) for r in records if is_number(r.get("model_tokens")))
    tool_calls = [
        {
            "span_id": r["span_id"],
            "tool_name": r["tool_name"],
            "status": r["status"],
            "error_code": r.get("error_code"),
            "duration_ms": durations[r["span_id"]],
            "self_ms": self_ms(r["span_id"]),
        }
        for r in ordered
        if is_text(r.get("tool_name"))
    ]
    first_error = _first_error(records, error_values)
    critical_ms, critical_chain = critical(root["span_id"])
    return {
        "trace_id": trace_id,
        "request_id": root["request_id"],
        "root_span_id": root["span_id"],
        "status": "error" if first_error else "ok",
        "root_ms": durations[root["span_id"]],
        "critical_path_ms": critical_ms,
        "critical_path_span_ids": critical_chain,
        "uncovered_wait_ms": round(durations[root["span_id"]] - critical_ms, 3),
        "tokens": tokens,
        "tool_calls": tool_calls,
        "first_error_span": first_error,
        "spans": spans,
    }


def run_trace(logs_path: str, contract: dict[str, Any]) -> dict[str, Any]:
    section = _validate_contract(contract)
    required: list[str] = list(section["required_fields"])
    nullable = set(section["nullable_fields"])
    allowed_status = set(section["allowed_status"])
    error_values = set(section["error_status_values"])
    allowed_levels = section.get("allowed_levels")
    root_value = section["root_parent_value"]
    records = load_jsonl(logs_path, "日志 JSONL")

    if not records:
        return report("trace", logs_path, [skipped("non_empty", "日志为空，没有可还原的 trace")])

    checks: list[dict[str, Any]] = [check("pass", "non_empty", f"{len(records)} 条记录")]

    # 1. 必需字段
    missing: list[str] = []
    complete: list[dict[str, Any]] = []
    for record in records:
        absent = [field for field in required if field not in record]
        if absent:
            missing.append(f"第 {record['_line']} 行缺 {', '.join(absent)}")
            continue
        none_fields = [field for field in required if field not in nullable and record[field] is None]
        if none_fields:
            missing.append(f"第 {record['_line']} 行字段为 null：{', '.join(none_fields)}")
            continue
        complete.append(record)
    if missing:
        checks.append(check("fail", "required_fields", "; ".join(missing[:6])))
    else:
        checks.append(check("pass", "required_fields", f"{len(records)} 条记录均含必需字段"))

    if not complete:
        checks.append(skipped("allowed_values", "没有字段完整的记录"))
        for check_id in (
            "timestamps",
            "durations",
            "parent_links",
            "parent_child_time_order",
            "optional_field_types",
            "reconstruct",
        ):
            checks.append(skipped(check_id, "没有字段完整的记录，跳过该检查"))
        result = report("trace", logs_path, checks)
        result.update({"traces": [], "trace_count": 0, "error_trace_count": 0})
        return result

    # 2. 状态/级别允许值
    bad_values: list[str] = []
    for record in complete:
        if record["status"] not in allowed_status:
            bad_values.append(f"第 {record['_line']} 行 status={record['status']!r}")
        if allowed_levels is not None and record["level"] not in allowed_levels:
            bad_values.append(f"第 {record['_line']} 行 level={record['level']!r}")
    if bad_values:
        checks.append(check("fail", "allowed_values", "; ".join(bad_values[:6])))
    else:
        checks.append(check("pass", "allowed_values", "status/level 均在允许值内"))

    # 3. 时间戳与时长
    parsed: dict[int, tuple[datetime, datetime, datetime]] = {}
    time_errors: list[str] = []
    for record in complete:
        try:
            parsed[record["_line"]] = (
                parse_utc(record["ts"], "ts"),
                parse_utc(record["start_ts"], "start_ts"),
                parse_utc(record["end_ts"], "end_ts"),
            )
        except (ValueError, TypeError) as exc:
            time_errors.append(f"第 {record['_line']} 行：{exc}")
    time_ok = [record for record in complete if record["_line"] in parsed]
    if time_errors:
        checks.append(check("fail", "timestamps", "; ".join(time_errors[:4])))
    else:
        checks.append(check("pass", "timestamps", f"{len(complete)} 条记录时间戳合法"))

    duration_errors: list[str] = []
    for record in time_ok:
        _ts, start, end = parsed[record["_line"]]
        if end < start:
            duration_errors.append(f"第 {record['_line']} 行 end_ts 早于 start_ts")
    if duration_errors:
        checks.append(check("fail", "durations", "; ".join(duration_errors[:6])))
    else:
        checks.append(check("pass", "durations", f"{len(time_ok)} 个 Span 时长非负"))

    # 4. 按 trace_id 重组父子关系
    grouped: dict[str, list[dict[str, Any]]] = {}
    for record in complete:
        grouped.setdefault(str(record["trace_id"]), []).append(record)

    link_errors: list[str] = []
    linked_traces: dict[str, list[dict[str, Any]]] = {}
    for trace_id, items in grouped.items():
        ids = [item["span_id"] for item in items]
        if len(set(ids)) != len(ids):
            link_errors.append(f"trace {trace_id} 存在重复 span_id")
            continue
        id_set = set(ids)
        roots = [item for item in items if _is_root(item, root_value)]
        if len(roots) != 1:
            link_errors.append(f"trace {trace_id} 根 Span 数量为 {len(roots)}（应为 1）")
        for item in items:
            parent = item["parent_span_id"]
            if _is_root(item, root_value):
                continue
            if parent not in id_set:
                link_errors.append(f"trace {trace_id} 的孤立 Span {item['span_id']}（父 {parent} 不存在）")
        cyclic = False
        for item in items:
            seen: set[str] = set()
            cursor = item
            while not _is_root(cursor, root_value):
                if cursor["span_id"] in seen:
                    link_errors.append(f"trace {trace_id} 存在父子环（{item['span_id']}）")
                    cyclic = True
                    break
                seen.add(cursor["span_id"])
                parent = cursor["parent_span_id"]
                cursor = next((x for x in items if x["span_id"] == parent), None)
                if cursor is None:
                    break
        if not cyclic and len(roots) == 1 and len(set(ids)) == len(ids):
            linked_traces[trace_id] = items
    if link_errors:
        checks.append(check("fail", "parent_links", "; ".join(link_errors[:6])))
    else:
        checks.append(check("pass", "parent_links", f"{len(grouped)} 条 trace 均有唯一根与合法父子关系"))

    # 5. 子 Span 落在父 Span 时间范围内（时钟偏移/倒退）
    order_errors: list[str] = []
    for trace_id, items in linked_traces.items():
        if any(item["_line"] not in parsed for item in items):
            continue
        by_id = {item["span_id"]: item for item in items}
        for item in items:
            if _is_root(item, root_value):
                continue
            parent_span = by_id[item["parent_span_id"]]
            c_start, c_end = parsed[item["_line"]][1], parsed[item["_line"]][2]
            p_start, p_end = parsed[parent_span["_line"]][1], parsed[parent_span["_line"]][2]
            if c_start < p_start or c_end > p_end:
                order_errors.append(
                    f"trace {trace_id} 子 Span {item['span_id']} 超出父 Span {item['parent_span_id']} 时间范围（时钟偏移或时钟倒退）"
                )
    if order_errors:
        checks.append(check("fail", "parent_child_time_order", "; ".join(order_errors[:6])))
    else:
        checks.append(check("pass", "parent_child_time_order", "子 Span 均落在父 Span 时间范围内"))

    # 6. 可选字段类型（缺省不阻断）
    type_errors: list[str] = []
    for record in complete:
        tokens = record.get("model_tokens")
        if tokens is not None and (not is_number(tokens) or tokens < 0):
            type_errors.append(f"第 {record['_line']} 行 model_tokens 非负数：{tokens!r}")
        error_code = record.get("error_code")
        if error_code is not None and not isinstance(error_code, str):
            type_errors.append(f"第 {record['_line']} 行 error_code 不是字符串")
        tool_name = record.get("tool_name")
        if tool_name is not None and not isinstance(tool_name, str):
            type_errors.append(f"第 {record['_line']} 行 tool_name 不是字符串")
    if type_errors:
        checks.append(check("fail", "optional_field_types", "; ".join(type_errors[:6])))
    else:
        checks.append(check("pass", "optional_field_types", "可选字段类型合法（缺省不阻断）"))

    # 7. 还原调用链：只有前面各项全部无 fail 才还原
    failed_ids = {item["id"] for item in checks if item["status"] == "fail"}
    traces: list[dict[str, Any]] = []
    if failed_ids:
        checks.append(skipped("reconstruct", f"前置检查失败（{', '.join(sorted(failed_ids))}），跳过调用链还原"))
    else:
        traces = [_reconstruct(trace_id, grouped[trace_id], root_value, error_values) for trace_id in grouped]
        traces.sort(key=lambda item: item["trace_id"])
        checks.append(check("pass", "reconstruct", f"还原 {len(traces)} 条 trace"))

    result = report("trace", logs_path, checks)
    result["traces"] = traces
    result["trace_count"] = len(traces)
    result["error_trace_count"] = sum(1 for item in traces if item["status"] == "error")
    return result
