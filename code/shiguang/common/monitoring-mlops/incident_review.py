"""incident：事故记录校验（时间线升序、证据引用、根因证据、缓解/回滚、行动项负责人/截止/验证）。

只校验事故记录字段与一致性；缺必需字段、时间线倒序、缺证据引用、根因无证据、
行动项缺负责人/截止/验证 → fail；可选 lessons 缺失 → skip 写原因。
无责复盘：这里不会用“人为失误”当根因结论，只检查证据是否落到具体环节。
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

from common import (
    CheckError,
    check,
    load_json,
    parse_utc,
    report,
    require_keys,
    require_section,
    skipped,
)

REQUIRED_CONTRACT_KEYS = [
    "required_fields",
    "allowed_severities",
    "allowed_evidence_types",
    "nested_fields",
    "optional_fields",
]


def _validate_contract(contract: dict[str, Any]) -> dict[str, Any]:
    section = require_section(contract, "incident")
    require_keys(section, REQUIRED_CONTRACT_KEYS, "incident")
    if not isinstance(section["required_fields"], list) or not section["required_fields"]:
        raise CheckError("契约 incident.required_fields 必须是非空列表")
    if not isinstance(section["allowed_severities"], list) or not section["allowed_severities"]:
        raise CheckError("契约 incident.allowed_severities 必须是非空列表")
    if not isinstance(section["allowed_evidence_types"], list) or not section["allowed_evidence_types"]:
        raise CheckError("契约 incident.allowed_evidence_types 必须是非空列表")
    nested = section["nested_fields"]
    if not isinstance(nested, dict):
        raise CheckError("契约 incident.nested_fields 必须是对象")
    for key in (
        "timeline_item_fields",
        "evidence_item_fields",
        "root_cause_fields",
        "mitigation_fields",
        "rollback_fields",
        "action_item_fields",
        "impact_fields",
    ):
        if not isinstance(nested.get(key), list) or not nested[key]:
            raise CheckError(f"契约 incident.nested_fields.{key} 必须是非空列表")
    return section


def _is_empty(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, str):
        return not value.strip()
    if isinstance(value, (list, dict)):
        return not value
    return False


def _missing_fields(item: Any, fields: list[str]) -> list[str]:
    if not isinstance(item, dict):
        return list(fields)
    return [field for field in fields if field not in item or _is_empty(item[field])]


def _parse_date(value: Any) -> date | None:
    if not isinstance(value, str):
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def run_incident(incident_path: str, contract: dict[str, Any]) -> dict[str, Any]:
    section = _validate_contract(contract)
    incident = load_json(incident_path, "事故记录")
    nested = section["nested_fields"]
    allowed_sev = set(section["allowed_severities"])
    allowed_ev = set(section["allowed_evidence_types"])

    checks: list[dict[str, Any]] = []
    required = section["required_fields"]
    missing = _missing_fields(incident, required)
    if missing:
        checks.append(check("fail", "required_fields", f"缺字段：{', '.join(missing)}"))
        for check_id in (
            "severity",
            "detected_at",
            "evidence_refs",
            "timeline",
            "root_cause",
            "mitigation",
            "rollback",
            "action_items",
        ):
            checks.append(skipped(check_id, "必需字段缺失，跳过对应检查"))
        result = report("incident", incident_path, checks)
        result.update({"completeness": round(0.0, 6), "incident_id": incident.get("incident_id")})
        return result
    checks.append(check("pass", "required_fields", "必需字段齐全"))

    if incident["severity"] in allowed_sev:
        checks.append(check("pass", "severity", str(incident["severity"])))
    else:
        checks.append(check("fail", "severity", f"严重级不在允许值内：{incident['severity']!r}"))

    detected_dt: datetime | None = None
    try:
        detected_dt = parse_utc(incident["detected_at"], "detected_at")
        checks.append(check("pass", "detected_at", incident["detected_at"]))
    except ValueError as exc:
        checks.append(check("fail", "detected_at", str(exc)))

    # 证据引用
    evidence_list = incident["evidence_refs"]
    evidence_ids: set[str] = set()
    evidence_errors: list[str] = []
    if not isinstance(evidence_list, list):
        evidence_errors.append("evidence_refs 必须是列表")
    else:
        for index, item in enumerate(evidence_list, start=1):
            absent = _missing_fields(item, nested["evidence_item_fields"])
            if absent:
                evidence_errors.append(f"第 {index} 条证据缺字段：{', '.join(absent)}")
                continue
            if item["type"] not in allowed_ev:
                evidence_errors.append(f"第 {index} 条证据类型不在允许值内：{item['type']!r}")
            if item["evidence_id"] in evidence_ids:
                evidence_errors.append(f"证据 id 重复：{item['evidence_id']}")
            evidence_ids.add(str(item["evidence_id"]))
    if not evidence_list:
        evidence_errors.append("evidence_refs 为空")
    if evidence_errors:
        checks.append(check("fail", "evidence_refs", "; ".join(evidence_errors)))
    else:
        checks.append(check("pass", "evidence_refs", f"{len(evidence_list)} 条证据引用"))

    # 时间线
    timeline = incident["timeline"]
    timeline_errors: list[str] = []
    if not isinstance(timeline, list) or not timeline:
        timeline_errors.append("timeline 必须是非空列表")
    else:
        previous: datetime | None = None
        for index, item in enumerate(timeline, start=1):
            absent = _missing_fields(item, nested["timeline_item_fields"])
            if absent:
                timeline_errors.append(f"第 {index} 条时间线缺字段：{', '.join(absent)}")
                continue
            try:
                ts_dt = parse_utc(item["ts"], f"第 {index} 条时间线 ts")
            except ValueError as exc:
                timeline_errors.append(str(exc))
                continue
            ref = item.get("evidence_id")
            if ref is not None and str(ref) not in evidence_ids:
                timeline_errors.append(f"第 {index} 条时间线引用未登记证据 {ref!r}")
            if previous is not None and ts_dt < previous:
                timeline_errors.append(f"第 {index} 条时间线时间倒序（{item['ts']} 早于上一条）")
            previous = ts_dt
    if timeline_errors:
        checks.append(check("fail", "timeline", "; ".join(timeline_errors)))
    else:
        checks.append(check("pass", "timeline", f"{len(timeline)} 条，按时间升序"))

    # 影响
    impact = incident["impact"]
    impact_missing = _missing_fields(impact, nested["impact_fields"])
    if impact_missing:
        checks.append(check("fail", "impact", f"impact 缺字段：{', '.join(impact_missing)}"))
    else:
        checks.append(check("pass", "impact", "影响说明完整"))

    # 根因与证据
    root_cause = incident["root_cause"]
    root_missing = _missing_fields(root_cause, nested["root_cause_fields"])
    if root_missing:
        checks.append(check("fail", "root_cause", f"root_cause 缺字段：{', '.join(root_missing)}"))
    else:
        refs = root_cause.get("evidence_ids")
        if not isinstance(refs, list) or not refs:
            checks.append(check("fail", "root_cause", "根因没有引用任何证据（evidence_ids 为空）"))
        else:
            unknown = [str(item) for item in refs if str(item) not in evidence_ids]
            if unknown:
                checks.append(check("fail", "root_cause", f"根因引用了未登记证据：{', '.join(unknown)}"))
            else:
                checks.append(check("pass", "root_cause", f"根因引用 {len(refs)} 条证据"))

    # 缓解与回滚
    for name, fields_key in (("mitigation", "mitigation_fields"), ("rollback", "rollback_fields")):
        block = incident[name]
        absent = _missing_fields(block, nested[fields_key])
        if absent:
            checks.append(check("fail", name, f"{name} 缺字段：{', '.join(absent)}"))
            continue
        try:
            parse_utc(block["ts"], f"{name}.ts")
        except ValueError as exc:
            checks.append(check("fail", name, str(exc)))
            continue
        checks.append(check("pass", name, "动作/时间/结果齐全"))

    # 行动项
    action_items = incident["action_items"]
    action_errors: list[str] = []
    detected_date = detected_dt.date() if detected_dt is not None else None
    if not isinstance(action_items, list) or not action_items:
        action_errors.append("action_items 必须是非空列表")
    else:
        for index, item in enumerate(action_items, start=1):
            absent = _missing_fields(item, nested["action_item_fields"])
            if absent:
                action_errors.append(f"第 {index} 条行动项缺字段：{', '.join(absent)}")
                continue
            due = _parse_date(item["due"])
            if due is None:
                action_errors.append(f"第 {index} 条行动项 due 不是 YYYY-MM-DD：{item['due']!r}")
            elif detected_date is not None and due < detected_date:
                action_errors.append(f"第 {index} 条行动项截止日期早于发现日期")
    if action_errors:
        checks.append(check("fail", "action_items", "; ".join(action_errors)))
    else:
        checks.append(check("pass", "action_items", f"{len(action_items)} 条行动项均含负责人/截止/验证"))

    # 可选 lessons
    if "lessons" in section.get("optional_fields", []) and _is_empty(incident.get("lessons")):
        checks.append(skipped("lessons", "未提供可选 lessons（复盘经验）；不影响必填项判定"))
    elif "lessons" in incident:
        checks.append(check("pass", "lessons", "已提供 lessons"))

    passed = sum(1 for item in checks if item["status"] == "pass")
    failed = sum(1 for item in checks if item["status"] == "fail")
    completeness = round(passed / (passed + failed), 6) if (passed + failed) else 0.0
    result = report("incident", incident_path, checks)
    result.update({"completeness": completeness, "incident_id": incident.get("incident_id")})
    return result
