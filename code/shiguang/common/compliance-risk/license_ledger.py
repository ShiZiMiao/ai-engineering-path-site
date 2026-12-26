"""license_ledger：数据/内容/代码/模型/生成内容的许可与授权链台账校验。

只校验记录字段、许可状态、允许用途、义务与来源证据，不判断具体法律效力、不提供法律意见。
许可不明、缺来源或证据、用途越出许可、商用/再分发与义务冲突、结论未放行 → fail；
空台账 → skip 写原因；缺契约/契约缺段 → 退出 2。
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
    report,
    require_keys,
    require_section,
    skipped,
)

REQUIRED_CONTRACT_KEYS = [
    "required_fields",
    "allowed_component_types",
    "allowed_license_status",
    "allowed_decisions",
    "required_obligation_fields",
    "allowed_obligation_types",
    "evidence_required",
    "evidence_fields",
]
REQUIRED_LIST_KEYS = [
    "required_fields",
    "allowed_component_types",
    "allowed_license_status",
    "allowed_decisions",
    "required_obligation_fields",
    "allowed_obligation_types",
    "evidence_fields",
]
BLOCKING_LICENSE_STATUS = {"unknown", "needs_review", "prohibited"}


def _validate_contract(contract: dict[str, Any]) -> dict[str, Any]:
    section = require_section(contract, "license")
    require_keys(section, REQUIRED_CONTRACT_KEYS, "license")
    for key in REQUIRED_LIST_KEYS:
        if not isinstance(section[key], list) or not section[key]:
            raise CheckError(f"契约 license.{key} 必须是非空列表")
    if not isinstance(section["evidence_required"], bool):
        raise CheckError("契约 license.evidence_required 必须是布尔值")
    return section


def _bullets(values: list[str]) -> str:
    return "; ".join(values)


def _check_item(item: Any, section: dict[str, Any]) -> tuple[str, list[str], str]:
    findings: list[str] = []
    if not isinstance(item, dict):
        return "item?", ["条目不是对象"], "fail"
    component_id = item.get("component_id")
    label = str(component_id) if is_text(component_id) else "item?"

    missing = missing_fields(item, section["required_fields"])
    if missing:
        findings.append(f"缺字段：{', '.join(missing)}")

    component_type = item.get("component_type")
    if is_text(component_type) and component_type not in section["allowed_component_types"]:
        findings.append(f"组件类型不在允许值内：{component_type!r}")
    license_status = item.get("license_status")
    if is_text(license_status) and license_status not in section["allowed_license_status"]:
        findings.append(f"许可状态不在允许值内：{license_status!r}")
    if license_status in BLOCKING_LICENSE_STATUS:
        findings.append(f"许可状态为 {license_status}，不得放行")
    decision = item.get("decision")
    if is_text(decision) and decision not in section["allowed_decisions"]:
        findings.append(f"结论不在允许值内：{decision!r}")
    if is_text(decision) and decision != "allow":
        findings.append(f"结论为 {decision}，未放行")

    allowed_uses = item.get("allowed_uses")
    allowed_set: set[str] = set()
    if isinstance(allowed_uses, list) and allowed_uses:
        if not all(is_text(use) for use in allowed_uses):
            findings.append("allowed_uses 只能包含非空字符串")
        allowed_set = {use for use in allowed_uses if is_text(use)}
    elif allowed_uses is not None and "allowed_uses" not in missing:
        findings.append("allowed_uses 必须是非空列表")

    planned_uses = item.get("planned_uses")
    if planned_uses is not None:
        if not isinstance(planned_uses, list) or not all(is_text(use) for use in planned_uses):
            findings.append("planned_uses 必须是非空字符串列表")
        else:
            outside = [use for use in planned_uses if use not in allowed_set]
            if outside:
                findings.append(f"用途越出许可：{', '.join(outside)}")

    obligations = item.get("obligations")
    obligation_types: set[str] = set()
    if obligations is not None:
        if not isinstance(obligations, list):
            findings.append("obligations 必须是列表")
        else:
            for index, obligation in enumerate(obligations, start=1):
                if not isinstance(obligation, dict):
                    findings.append(f"第 {index} 条义务不是对象")
                    continue
                absent = missing_fields(obligation, section["required_obligation_fields"])
                if absent:
                    findings.append(f"第 {index} 条义务缺字段：{', '.join(absent)}")
                otype = obligation.get("type")
                if is_text(otype):
                    if otype not in section["allowed_obligation_types"]:
                        findings.append(f"第 {index} 条义务类型不在允许值内：{otype!r}")
                    obligation_types.add(otype)
    if license_status == "conditional" and not obligations:
        findings.append("条件许可必须列明义务")
    required_obligations = item.get("required_obligations")
    if required_obligations is not None:
        if not isinstance(required_obligations, list) or not all(is_text(otype) for otype in required_obligations):
            findings.append("required_obligations 必须是非空字符串列表")
        else:
            absent_obligations = [otype for otype in required_obligations if otype not in obligation_types]
            if absent_obligations:
                findings.append(f"缺义务：{', '.join(absent_obligations)}")
    planned_set = set(planned_uses) if isinstance(planned_uses, list) else set()
    if "non_commercial" in obligation_types and "commercial_use" in planned_set:
        findings.append("非商用义务与商用用途冲突")
    if "limited_use" in obligation_types and "redistribution" in planned_set:
        findings.append("有限使用义务与再分发用途冲突")

    evidence_ref = item.get("evidence_ref")
    if section["evidence_required"]:
        if not isinstance(evidence_ref, dict):
            findings.append("缺来源证据 evidence_ref（须为对象）")
        else:
            absent = missing_fields(evidence_ref, section["evidence_fields"])
            if absent:
                findings.append(f"证据缺字段：{', '.join(absent)}")
            if is_text(evidence_ref.get("date")) and parse_date(evidence_ref.get("date")) is None:
                findings.append(f"证据日期不是 YYYY-MM-DD：{evidence_ref.get('date')!r}")

    status = "fail" if findings else "pass"
    return label, findings, status


def run_license(ledger_path: str, contract: dict[str, Any]) -> dict[str, Any]:
    section = _validate_contract(contract)
    ledger = load_json(ledger_path, "许可与授权链台账")
    items = ledger.get("items")
    if not isinstance(items, list):
        raise CheckError("许可与授权链台账缺少 items 列表")
    if not items:
        result = report("license", ledger_path, [skipped("items", "许可与授权链台账为空，无条目可检查")])
        result["items"] = []
        return result

    checks: list[dict[str, Any]] = []
    out_items: list[dict[str, Any]] = []
    for index, item in enumerate(items, start=1):
        label, findings, status = _check_item(item, section)
        check_id = f"item:{label}" if label != "item?" else f"item:{index}"
        checks.append(check(status, check_id, findings[0] if findings else "许可链与证据齐全"))
        if len(findings) > 1:
            checks[-1]["detail"] = _bullets(findings)
        if isinstance(item, dict):
            out_item = dict(item)
        else:
            out_item = {"raw": item}
        out_item["item_id"] = check_id.split(":", 1)[1]
        out_item["findings"] = findings
        out_item["status"] = status
        out_items.append(out_item)

    result = report("license", ledger_path, checks)
    result["items"] = out_items
    return result
