"""incident_report：合规事件记录、报告/备案决策、证据保全、纠正措施与演练复盘检查。

沿用事故复盘口径（时间线、证据、根因、纠正措施），只补合规事件类型、受影响方、
报告决策与证据保全；不核查报告是否符合某法域时限、不判断是否必须备案。
缺必需字段、时间线倒挂、缺证据、纠正措施缺负责人/验证、报告决策缺原因或期限 → fail；
`pending_legal_review` 须有 owner 与 due 并记 `skip`（不算通过）；可选 lessons/drill 缺失 → skip 写原因。
"""

from __future__ import annotations

from typing import Any

from common import (
    CheckError,
    check,
    is_text,
    load_json,
    missing_fields,
    parse_date,
    parse_utc,
    report,
    require_keys,
    require_section,
    skipped,
)

REQUIRED_CONTRACT_KEYS = [
    "required_fields",
    "allowed_incident_types",
    "allowed_severities",
    "allowed_reporting_decisions",
    "evidence_fields",
    "timeline_fields",
    "containment_fields",
    "reporting_fields",
    "corrective_action_fields",
    "optional_fields",
]
REQUIRED_LIST_KEYS = [
    "required_fields",
    "allowed_incident_types",
    "allowed_severities",
    "allowed_reporting_decisions",
    "evidence_fields",
    "timeline_fields",
    "containment_fields",
    "reporting_fields",
    "corrective_action_fields",
    "optional_fields",
]


def _validate_contract(contract: dict[str, Any]) -> dict[str, Any]:
    section = require_section(contract, "incident")
    require_keys(section, REQUIRED_CONTRACT_KEYS, "incident")
    for key in REQUIRED_LIST_KEYS:
        if not isinstance(section[key], list) or not section[key]:
            raise CheckError(f"契约 incident.{key} 必须是非空列表")
    return section


def _check_evidence(evidence_refs: Any, fields: list[str]) -> tuple[list[str], set[str]]:
    errors: list[str] = []
    ids: set[str] = set()
    if not isinstance(evidence_refs, list) or not evidence_refs:
        return ["evidence_refs 必须是非空列表"], ids
    for index, item in enumerate(evidence_refs, start=1):
        if not isinstance(item, dict):
            errors.append(f"第 {index} 条证据不是对象")
            continue
        absent = missing_fields(item, fields)
        if absent:
            errors.append(f"第 {index} 条证据缺字段：{', '.join(absent)}")
            continue
        evidence_id = str(item["evidence_id"])
        if evidence_id in ids:
            errors.append(f"证据 id 重复：{evidence_id}")
        ids.add(evidence_id)
    return errors, ids


def _check_timeline(timeline: Any, fields: list[str], evidence_ids: set[str]) -> tuple[list[str], Any]:
    errors: list[str] = []
    detected: Any = None
    if not isinstance(timeline, list) or not timeline:
        return ["timeline 必须是非空列表"], detected
    previous = None
    for index, item in enumerate(timeline, start=1):
        if not isinstance(item, dict):
            errors.append(f"第 {index} 条时间线不是对象")
            continue
        absent = missing_fields(item, fields)
        if absent:
            errors.append(f"第 {index} 条时间线缺字段：{', '.join(absent)}")
            continue
        try:
            ts = parse_utc(item["ts"], f"第 {index} 条时间线 ts")
        except ValueError as exc:
            errors.append(str(exc))
            continue
        ref = item.get("evidence_id")
        if ref is not None and str(ref) not in evidence_ids:
            errors.append(f"第 {index} 条时间线引用未登记证据 {ref!r}")
        if previous is not None and ts < previous:
            errors.append(f"第 {index} 条时间线时间倒挂（{item['ts']} 早于上一条）")
        previous = ts
    return errors, detected


def _check_reporting(
    reporting: Any,
    section: dict[str, Any],
    evidence_ids: set[str],
) -> tuple[list[str], str | None, list[str]]:
    """返回 (findings, decision, skip reasons)。"""
    findings: list[str] = []
    if not isinstance(reporting, dict):
        return ["reporting_decision 必须是对象"], None, []
    absent = missing_fields(reporting, section["reporting_fields"])
    if absent:
        findings.append(f"reporting_decision 缺字段：{', '.join(absent)}")
    decision = reporting.get("decision")
    allowed = set(section["allowed_reporting_decisions"])
    if is_text(decision) and decision not in allowed:
        findings.append(f"reporting decision 不在允许值内：{decision!r}")
    due = reporting.get("due")
    if is_text(due) and parse_date(due) is None:
        findings.append(f"reporting due 不是 YYYY-MM-DD：{due!r}")
    evidence_ref = reporting.get("evidence_ref")
    if is_text(evidence_ref) and evidence_ids and evidence_ref not in evidence_ids:
        findings.append(f"reporting evidence_ref 引用未登记证据：{evidence_ref!r}")
    if decision in ("reported", "not_required"):
        if not is_text(reporting.get("approver")):
            findings.append(f"reporting decision 为 {decision} 时必须有审批记录 approver")
    skip_reasons: list[str] = []
    if decision == "pending_legal_review":
        skip_reasons.append("待法务确认，reporting_decision=pending_legal_review，跳过是否报告/备案的法律判断")
    return findings, decision if is_text(decision) else None, skip_reasons


def _check_corrective_actions(
    actions: Any,
    fields: list[str],
    detected_date: Any,
) -> list[str]:
    errors: list[str] = []
    if not isinstance(actions, list) or not actions:
        return ["corrective_actions 必须是非空列表"]
    for index, item in enumerate(actions, start=1):
        if not isinstance(item, dict):
            errors.append(f"第 {index} 条纠正措施不是对象")
            continue
        absent = missing_fields(item, fields)
        if absent:
            errors.append(f"第 {index} 条纠正措施缺字段：{', '.join(absent)}")
            continue
        due = parse_date(item["due"])
        if due is None:
            errors.append(f"第 {index} 条纠正措施 due 不是 YYYY-MM-DD：{item['due']!r}")
        elif detected_date is not None and due < detected_date:
            errors.append(f"第 {index} 条纠正措施截止日期早于发现日期")
    return errors


def _check_drill(drill: Any) -> list[str]:
    """可选演练记录：若提供，须含场景与缺口及每条缺口的责任人与验证。"""
    if not isinstance(drill, dict):
        return ["drill 必须是对象"]
    errors: list[str] = []
    if not is_text(drill.get("scenario")):
        errors.append("drill 缺 scenario")
    gaps = drill.get("gaps")
    if not isinstance(gaps, list) or not gaps:
        errors.append("drill.gaps 必须是非空列表")
    else:
        for index, gap in enumerate(gaps, start=1):
            if not isinstance(gap, dict):
                errors.append(f"第 {index} 条演练缺口不是对象")
                continue
            absent = missing_fields(gap, ["gap", "owner", "verification"])
            if absent:
                errors.append(f"第 {index} 条演练缺口缺字段：{', '.join(absent)}")
    return errors


def run_incident(report_path: str, contract: dict[str, Any]) -> dict[str, Any]:
    section = _validate_contract(contract)
    record = load_json(report_path, "合规事件记录")
    checks: list[dict[str, Any]] = []

    missing = missing_fields(record, section["required_fields"])
    absent_keys = [field for field in section["required_fields"] if field not in record]
    if missing:
        checks.append(check("fail", "required_fields", f"缺字段或为空：{', '.join(missing)}"))
    else:
        checks.append(check("pass", "required_fields", "必需字段齐全"))
    if absent_keys:
        result = report("incident", report_path, checks)
        result.update(
            {
                "incident_id": record.get("incident_id"),
                "reporting_decision": None,
                "completeness": 0.0,
            }
        )
        return result

    incident_type = record.get("incident_type")
    if is_text(incident_type) and incident_type in set(section["allowed_incident_types"]):
        checks.append(check("pass", "incident_type", str(incident_type)))
    else:
        checks.append(check("fail", "incident_type", f"事件类型不在允许值内：{incident_type!r}"))

    severity = record.get("severity")
    if is_text(severity) and severity in set(section["allowed_severities"]):
        checks.append(check("pass", "severity", str(severity)))
    else:
        checks.append(check("fail", "severity", f"严重级不在允许值内：{severity!r}"))

    detected_dt = None
    try:
        detected_dt = parse_utc(record.get("detected_at"), "detected_at")
        checks.append(check("pass", "detected_at", str(record.get("detected_at"))))
    except ValueError as exc:
        checks.append(check("fail", "detected_at", str(exc)))

    affected = record.get("affected_parties")
    if isinstance(affected, list) and affected and all(is_text(party) for party in affected):
        checks.append(check("pass", "affected_parties", f"{len(affected)} 类受影响方"))
    else:
        checks.append(check("fail", "affected_parties", "affected_parties 必须是非空字符串列表"))

    evidence_errors, evidence_ids = _check_evidence(record.get("evidence_refs"), section["evidence_fields"])
    checks.append(
        check(
            "fail" if evidence_errors else "pass",
            "evidence_refs",
            "; ".join(evidence_errors) if evidence_errors else f"{len(evidence_ids)} 条证据引用",
        )
    )

    timeline_errors, _ = _check_timeline(record.get("timeline"), section["timeline_fields"], evidence_ids)
    checks.append(
        check(
            "fail" if timeline_errors else "pass",
            "timeline",
            "; ".join(timeline_errors) if timeline_errors else "时间线升序且引用已登记证据",
        )
    )

    containment = record.get("containment")
    containment_errors: list[str] = []
    if not isinstance(containment, dict):
        containment_errors.append("containment 必须是对象")
    else:
        absent = missing_fields(containment, section["containment_fields"])
        if absent:
            containment_errors.append(f"containment 缺字段：{', '.join(absent)}")
        else:
            try:
                parse_utc(containment["ts"], "containment.ts")
            except ValueError as exc:
                containment_errors.append(str(exc))
    checks.append(
        check(
            "fail" if containment_errors else "pass",
            "containment",
            "; ".join(containment_errors) if containment_errors else "控制/止损动作、时间与结果齐全",
        )
    )

    root_cause = record.get("root_cause")
    root_errors: list[str] = []
    if isinstance(root_cause, str):
        if not is_text(root_cause):
            root_errors.append("root_cause 为空")
    elif isinstance(root_cause, dict):
        if not is_text(root_cause.get("summary")):
            root_errors.append("root_cause 缺 summary")
        refs = root_cause.get("evidence_ids")
        if not isinstance(refs, list) or not refs:
            root_errors.append("根因没有引用任何证据（evidence_ids 为空）")
        else:
            unknown = [str(ref) for ref in refs if str(ref) not in evidence_ids]
            if unknown:
                root_errors.append(f"root_cause 引用未登记证据：{', '.join(unknown)}")
    else:
        root_errors.append("root_cause 必须是文本或对象")
    checks.append(
        check(
            "fail" if root_errors else "pass",
            "root_cause",
            "; ".join(root_errors) if root_errors else "根因有依据",
        )
    )

    reporting_errors, reporting_decision, skip_reasons = _check_reporting(
        record.get("reporting_decision"), section, evidence_ids
    )
    if reporting_errors:
        checks.append(check("fail", "reporting_decision", "; ".join(reporting_errors)))
    elif skip_reasons:
        checks.append(skipped("reporting_decision", skip_reasons[0]))
    else:
        checks.append(check("pass", "reporting_decision", f"decision={reporting_decision}"))

    owner = record.get("owner")
    if is_text(owner):
        checks.append(check("pass", "owner", str(owner)))
    else:
        checks.append(check("fail", "owner", "缺事件责任人 owner"))

    detected_date = detected_dt.date() if detected_dt is not None else None
    action_errors = _check_corrective_actions(
        record.get("corrective_actions"), section["corrective_action_fields"], detected_date
    )
    checks.append(
        check(
            "fail" if action_errors else "pass",
            "corrective_actions",
            "; ".join(action_errors) if action_errors else "纠正措施含负责人/截止/验证",
        )
    )

    if "lessons" in section["optional_fields"]:
        if not is_text(record.get("lessons")):
            checks.append(skipped("lessons", "未提供可选 lessons（复盘经验）"))
        else:
            checks.append(check("pass", "lessons", "已提供 lessons"))
    if "drill" in section["optional_fields"]:
        if record.get("drill") is None:
            checks.append(skipped("drill", "未提供可选 drill（演练复盘记录）"))
        else:
            drill_errors = _check_drill(record["drill"])
            checks.append(
                check(
                    "fail" if drill_errors else "pass",
                    "drill",
                    "; ".join(drill_errors) if drill_errors else "演练场景、缺口、责任人与验证齐全",
                )
            )

    passed = sum(1 for item in checks if item["status"] == "pass")
    failed = sum(1 for item in checks if item["status"] == "fail")
    completeness = round(passed / (passed + failed), 6) if (passed + failed) else 0.0
    result = report("incident", report_path, checks)
    result.update(
        {
            "incident_id": record.get("incident_id"),
            "reporting_decision": reporting_decision,
            "completeness": completeness,
        }
    )
    return result
