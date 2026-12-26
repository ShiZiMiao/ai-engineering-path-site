"""content_label：生成合成内容标识与披露记录校验。

按夹具显式给出的 label_policy 校验可见标识、机器可读元数据、对用户披露、生成记录与责任人、结论；
不判定具体法域是否要求某种标识形式、不判定版权归属、不把水印当防伪结论。
缺策略/契约 → 退出 2；无 AI 生成/辅助内容 → skip 写原因；必选项缺失或不满足策略 → fail。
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
    "allowed_source_types",
    "allowed_content_types",
    "allowed_decisions",
    "label_policy_fields",
    "metadata_required_keys",
    "record_fields",
]
REQUIRED_LIST_KEYS = [
    "required_fields",
    "allowed_source_types",
    "allowed_content_types",
    "allowed_decisions",
    "label_policy_fields",
    "metadata_required_keys",
    "record_fields",
]
AI_SOURCE_TYPES = {"ai_generated", "ai_assisted"}


def _validate_contract(contract: dict[str, Any]) -> dict[str, Any]:
    section = require_section(contract, "label")
    require_keys(section, REQUIRED_CONTRACT_KEYS, "label")
    for key in REQUIRED_LIST_KEYS:
        if not isinstance(section[key], list) or not section[key]:
            raise CheckError(f"契约 label.{key} 必须是非空列表")
    for source in ("ai_generated", "ai_assisted", "human"):
        if source not in section["allowed_source_types"]:
            raise CheckError(f"契约 label.allowed_source_types 必须含 {source}")
    return section


def _validate_policy(ledger: dict[str, Any], section: dict[str, Any]) -> dict[str, bool]:
    policy = ledger.get("label_policy")
    if not isinstance(policy, dict):
        raise CheckError("标识记录缺少 label_policy（策略须由夹具/调用方显式给出，契约不内置默认）")
    missing = [field for field in section["label_policy_fields"] if field not in policy]
    if missing:
        raise CheckError(f"label_policy 缺字段：{', '.join(missing)}")
    for field in section["label_policy_fields"]:
        if not isinstance(policy[field], bool):
            raise CheckError(f"label_policy.{field} 必须是布尔值")
    return {field: bool(policy[field]) for field in section["label_policy_fields"]}


def _check_item(item: Any, section: dict[str, Any], policy: dict[str, bool]) -> tuple[str, list[str], str]:
    findings: list[str] = []
    if not isinstance(item, dict):
        return "item?", ["条目不是对象"], "fail"
    content_id = item.get("content_id")
    label = str(content_id) if is_text(content_id) else "item?"

    missing = missing_fields(item, section["required_fields"])
    if missing:
        findings.append(f"缺字段：{', '.join(missing)}")

    source_type = item.get("source_type")
    content_type = item.get("content_type")
    decision = item.get("decision")
    if is_text(source_type) and source_type not in section["allowed_source_types"]:
        findings.append(f"来源类型不在允许值内：{source_type!r}")
    if is_text(content_type) and content_type not in section["allowed_content_types"]:
        findings.append(f"内容类型不在允许值内：{content_type!r}")
    if is_text(decision) and decision not in section["allowed_decisions"]:
        findings.append(f"结论不在允许值内：{decision!r}")

    if source_type == "human":
        if is_text(decision) and decision != "not_applicable":
            findings.append("人工内容结论应为 not_applicable")
        if findings:
            return label, findings, "fail"
        return label, findings, "not_applicable"

    if source_type not in AI_SOURCE_TYPES:
        if findings:
            return label, findings, "fail"
        return label, findings, "not_applicable"

    if is_text(decision) and decision != "allow":
        findings.append(f"结论为 {decision}，生成合成内容未放行")

    visible = item.get("visible_label")
    if policy["requires_visible"]:
        if not isinstance(visible, dict):
            findings.append("缺可见标识 visible_label（须为对象）")
        else:
            if visible.get("present") is not True:
                findings.append("可见标识未提供或 present 不为 true")
            if not is_text(visible.get("text")):
                findings.append("可见标识缺 text")

    metadata = item.get("metadata")
    if policy["requires_metadata"]:
        if not isinstance(metadata, dict):
            findings.append("缺机器可读元数据 metadata（须为对象）")
        else:
            absent_keys = [key for key in section["metadata_required_keys"] if key not in metadata]
            if absent_keys:
                findings.append(f"元数据缺字段：{', '.join(absent_keys)}")
            if metadata.get("ai_generated") is not True:
                findings.append("元数据 ai_generated 须为 true")
            if is_text(content_id) and metadata.get("content_id") != content_id:
                findings.append("元数据 content_id 与条目不一致")
            if is_text(source_type) and metadata.get("source_type") != source_type:
                findings.append("元数据 source_type 与条目不一致")

    disclosure = item.get("disclosure")
    if policy["requires_disclosure"]:
        if not isinstance(disclosure, dict):
            findings.append("缺对用户披露 disclosure（须为对象）")
        else:
            if disclosure.get("present") is not True:
                findings.append("对用户披露未提供或 present 不为 true")
            if not is_text(disclosure.get("text")):
                findings.append("对用户披露缺 text")

    record = item.get("record")
    if policy["requires_record"]:
        if not isinstance(record, dict):
            findings.append("缺生成记录 record（须为对象）")
        else:
            absent = missing_fields(record, section["record_fields"])
            if absent:
                findings.append(f"生成记录缺字段：{', '.join(absent)}")
            if is_text(record.get("labeled_at")) and parse_date(record.get("labeled_at")) is None:
                findings.append(f"生成记录 labeled_at 不是 YYYY-MM-DD：{record.get('labeled_at')!r}")
            if is_text(content_id) and is_text(record.get("content_ref")) and record["content_ref"] != content_id:
                findings.append("生成记录 content_ref 与条目 content_id 不一致")
            owner = item.get("owner")
            if is_text(owner) and is_text(record.get("owner")) and record["owner"] != owner:
                findings.append("生成记录 owner 与条目 owner 不一致")

    status = "fail" if findings else "pass"
    return label, findings, status


def run_label(ledger_path: str, contract: dict[str, Any]) -> dict[str, Any]:
    section = _validate_contract(contract)
    ledger = load_json(ledger_path, "生成合成内容标识与披露记录")
    policy = _validate_policy(ledger, section)
    items = ledger.get("items")
    if not isinstance(items, list):
        raise CheckError("标识记录缺少 items 列表")
    if not items:
        result = report("label", ledger_path, [skipped("items", "标识记录为空，无条目可检查")])
        result["items"] = []
        return result

    ai_items = [item for item in items if isinstance(item, dict) and item.get("source_type") in AI_SOURCE_TYPES]
    if not ai_items:
        result = report("label", ledger_path, [skipped("items", "记录中没有 AI 生成或辅助内容，标识/披露检查不适用")])
        result["items"] = [
            {"content_id": item.get("content_id") if isinstance(item, dict) else None, "status": "skip"}
            for item in items
        ]
        return result

    checks: list[dict[str, Any]] = []
    out_items: list[dict[str, Any]] = []
    not_applicable: list[str] = []
    for index, item in enumerate(items, start=1):
        label, findings, status = _check_item(item, section, policy)
        check_id = f"item:{label}" if label != "item?" else f"item:{index}"
        if status == "not_applicable":
            not_applicable.append(check_id.split(":", 1)[1])
        elif status == "fail":
            checks.append(check("fail", check_id, "; ".join(findings)))
        else:
            detail = "; ".join(findings) if findings else "标识、元数据、披露与记录齐全"
            checks.append(check("pass", check_id, detail))
        out_item = dict(item) if isinstance(item, dict) else {"raw": item}
        out_item["item_id"] = check_id.split(":", 1)[1]
        out_item["findings"] = findings
        out_item["status"] = status
        out_items.append(out_item)

    result = report("label", ledger_path, checks)
    result["items"] = out_items
    result["label_policy"] = policy
    result["not_applicable"] = not_applicable
    return result
