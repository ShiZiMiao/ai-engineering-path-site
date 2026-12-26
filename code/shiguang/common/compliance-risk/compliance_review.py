"""compliance_review：合规运营复核台账校验（责任人、复核周期、逾期、例外、版本关联与第三人检查）。

校验周期与条目字段、责任人/复核人/证据、复核日期与下次到期、状态与整改、例外审批/到期、
`pending_legal_review` 的 owner/due、版本指针一致与可选第三人检查。
逾期、缺责任人/复核人/证据、阻断项无整改、例外无到期日/审批、`pending_legal_review` 无 owner/due、
版本不一致 → fail；`not_reviewed`、可选 `third_party_audit` 缺失、空 items → skip 写原因；
缺契约 → 退出 2。不输出“合规通过证书”，不给出法律合规结论。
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
    "required_item_fields",
    "allowed_item_status",
    "allowed_compliance_areas",
    "exception_fields",
    "optional_sections",
]
REQUIRED_LIST_KEYS = [
    "required_fields",
    "required_item_fields",
    "allowed_item_status",
    "allowed_compliance_areas",
    "exception_fields",
    "optional_sections",
]
THIRD_PARTY_FIELDS = ["supplier", "scope", "status", "evidence_ref", "owner", "checked_at"]


def _validate_contract(contract: dict[str, Any]) -> dict[str, Any]:
    section = require_section(contract, "review")
    require_keys(section, REQUIRED_CONTRACT_KEYS, "review")
    for key in REQUIRED_LIST_KEYS:
        if not isinstance(section[key], list) or not section[key]:
            raise CheckError(f"契约 review.{key} 必须是非空列表")
    return section


def _evidence_version(item: dict[str, Any]) -> tuple[str | None, str | None, list[str]]:
    """校验 evidence_ref 为对象 {ref, version} 或非空字符串；返回 (ref, version, 错误)。"""
    evidence = item.get("evidence_ref")
    if is_text(evidence):
        return evidence, None, []
    if isinstance(evidence, dict):
        errors: list[str] = []
        if not is_text(evidence.get("ref")):
            errors.append("evidence_ref 缺 ref")
        version = evidence.get("version")
        if not is_text(version):
            errors.append("evidence_ref 缺 version（版本指针）")
            version = None
        return (
            str(evidence.get("ref")) if is_text(evidence.get("ref")) else None,
            str(version) if version is not None else None,
            errors,
        )
    return None, None, ["evidence_ref 必须是非空字符串或含 ref/version 的对象"]


def _check_exception(
    exception: Any,
    section: dict[str, Any],
    cycle_date: Any,
) -> list[str]:
    """exception 为 None 表示无例外；提供时须有原因、补偿控制、审批与未到期日。"""
    if exception is None:
        return []
    if not isinstance(exception, dict):
        return ["exception 必须是对象或 null"]
    errors: list[str] = []
    absent = missing_fields(exception, section["exception_fields"])
    if absent:
        errors.append(f"exception 缺字段：{', '.join(absent)}")
    expires = parse_date(exception.get("expires_at"))
    if is_text(exception.get("expires_at")) and expires is None:
        errors.append(f"exception.expires_at 不是 YYYY-MM-DD：{exception.get('expires_at')!r}")
    if expires is not None and cycle_date is not None and expires < cycle_date:
        errors.append(f"exception 到期日 {exception.get('expires_at')} 已过期")
    return errors


def _check_remediation(item: dict[str, Any], status: str) -> list[str]:
    if status not in ("blocked", "needs_action"):
        return []
    remediation = item.get("remediation")
    if not isinstance(remediation, dict):
        return [f"状态为 {status} 但缺整改记录 remediation（须含 owner 与 due）"]
    absent = missing_fields(remediation, ["owner", "due"])
    if absent:
        return [f"整改记录缺字段：{', '.join(absent)}"]
    if parse_date(remediation.get("due")) is None:
        return [f"整改 due 不是 YYYY-MM-DD：{remediation.get('due')!r}"]
    return []


def _check_item(
    item: Any,
    index: int,
    section: dict[str, Any],
    cycle_date: Any,
) -> tuple[str, list[str], str]:
    if not isinstance(item, dict):
        return f"item:{index}", ["条目不是对象"], "fail"
    item_id = item.get("item_id")
    label = str(item_id) if is_text(item_id) else "item?"
    check_id = f"item:{label}" if label != "item?" else f"item:{index}"
    findings: list[str] = []

    required_without_exception = [field for field in section["required_item_fields"] if field != "exception"]
    absent = missing_fields(item, required_without_exception)
    if "exception" in section["required_item_fields"] and "exception" not in item:
        absent.append("exception")
    if absent:
        findings.append(f"缺字段：{', '.join(absent)}")

    area = item.get("compliance_area")
    if is_text(area) and area not in set(section["allowed_compliance_areas"]):
        findings.append(f"合规域不在允许值内：{area!r}")

    status = item.get("status")
    allowed_status = set(section["allowed_item_status"])
    if is_text(status) and status not in allowed_status:
        findings.append(f"状态不在允许值内：{status!r}")

    _ref, version, evidence_errors = _evidence_version(item)
    findings += evidence_errors
    asset_version = item.get("asset_version")
    if is_text(asset_version) and version is not None and version != asset_version:
        findings.append(f"版本指针不一致：asset_version={asset_version!r}，evidence_ref.version={version!r}")

    reviewed_at = parse_date(item.get("reviewed_at"))
    if is_text(item.get("reviewed_at")) and reviewed_at is None:
        findings.append(f"reviewed_at 不是 YYYY-MM-DD：{item.get('reviewed_at')!r}")
    if reviewed_at is not None and cycle_date is not None and reviewed_at > cycle_date:
        findings.append(f"reviewed_at {item.get('reviewed_at')} 晚于复核日期 {cycle_date}")

    next_due = parse_date(item.get("next_review_due"))
    if is_text(item.get("next_review_due")) and next_due is None:
        findings.append(f"next_review_due 不是 YYYY-MM-DD：{item.get('next_review_due')!r}")
    overdue = next_due is not None and cycle_date is not None and next_due < cycle_date
    if overdue:
        findings.append(f"复核逾期：next_review_due={item.get('next_review_due')} 早于复核日期 {cycle_date}")

    findings += _check_exception(item.get("exception"), section, cycle_date)
    findings += _check_remediation(item, status if is_text(status) else "")

    if status == "pending_legal_review":
        if not is_text(item.get("owner")):
            findings.append("pending_legal_review 缺责任人 owner")
        due = parse_date(item.get("due"))
        if due is None:
            findings.append("pending_legal_review 缺有效期限 due")

    if findings:
        return check_id, findings, "fail"
    if status in ("not_reviewed", "pending_legal_review"):
        return check_id, [], "skip"
    return check_id, [], "pass"


def _check_third_party(
    section: dict[str, Any],
    document: dict[str, Any],
    checks: list[dict[str, Any]],
) -> None:
    if "third_party_audit" not in section["optional_sections"]:
        return
    audit = document.get("third_party_audit")
    if audit is None:
        checks.append(skipped("third_party_audit", "未提供可选 third_party_audit（第三人/供应商检查）"))
        return
    errors: list[str] = []
    if not isinstance(audit, list) or not audit:
        errors.append("third_party_audit 必须是非空列表")
    else:
        for index, entry in enumerate(audit, start=1):
            if not isinstance(entry, dict):
                errors.append(f"第 {index} 条第三人检查不是对象")
                continue
            absent = missing_fields(entry, THIRD_PARTY_FIELDS)
            if absent:
                errors.append(f"第 {index} 条第三人检查缺字段：{', '.join(absent)}")
            checked_at = parse_date(entry.get("checked_at"))
            if is_text(entry.get("checked_at")) and checked_at is None:
                errors.append(f"第 {index} 条 checked_at 不是 YYYY-MM-DD：{entry.get('checked_at')!r}")
    checks.append(
        check(
            "fail" if errors else "pass",
            "third_party_audit",
            "; ".join(errors) if errors else f"{len(audit)} 条第三人检查记录",
        )
    )


def run_review(ledger_path: str, contract: dict[str, Any]) -> dict[str, Any]:
    section = _validate_contract(contract)
    ledger = load_json(ledger_path, "合规运营复核台账")
    items = ledger.get("items")
    if not isinstance(items, list):
        raise CheckError("复核台账缺 items 列表或不是列表")
    if not items:
        checks = [skipped("items", "复核台账为空，无条目可检查")]
        _check_third_party(section, ledger, checks)
        result = report("review", ledger_path, checks)
        result.update(
            {
                "cycle_id": ledger.get("cycle_id"),
                "items": [],
                "overdue": [],
                "blocked": [],
                "completeness": 0.0,
            }
        )
        return result

    missing = missing_fields(ledger, section["required_fields"])
    checks: list[dict[str, Any]] = []
    if missing:
        checks.append(check("fail", "required_fields", f"缺字段或为空：{', '.join(missing)}"))

    cycle_date = parse_date(ledger.get("review_date"))
    if cycle_date is None:
        checks.append(check("fail", "review_date", f"review_date 不是 YYYY-MM-DD：{ledger.get('review_date')!r}"))
    else:
        checks.append(check("pass", "review_date", str(ledger.get("review_date"))))

    if not is_text(ledger.get("reviewer")):
        checks.append(check("fail", "reviewer", "缺复核人 reviewer"))
    else:
        checks.append(check("pass", "reviewer", str(ledger.get("reviewer"))))
    if not is_text(ledger.get("owner")):
        checks.append(check("fail", "owner", "缺台账责任人 owner"))
    else:
        checks.append(check("pass", "owner", str(ledger.get("owner"))))
    out_items: list[dict[str, Any]] = []
    overdue_ids: list[str] = []
    blocked_ids: list[str] = []
    for index, item in enumerate(items, start=1):
        check_id, findings, status = _check_item(item, index, section, cycle_date)
        label = check_id.split(":", 1)[1]
        if status == "fail":
            checks.append(check("fail", check_id, "; ".join(findings)))
        elif status == "skip":
            reason = (
                "not_reviewed：本轮未复核，跳过（skip 不算通过）"
                if isinstance(item, dict) and item.get("status") == "not_reviewed"
                else "pending_legal_review：待法务确认，跳过（skip 不算通过）"
            )
            checks.append(skipped(check_id, reason))
        else:
            checks.append(check("pass", check_id, "责任人、证据、版本与复核日期齐全"))
        out_item = dict(item) if isinstance(item, dict) else {"raw": item}
        out_item.update({"item_id": label, "findings": findings, "status": status})
        out_items.append(out_item)
        if isinstance(item, dict) and item.get("status") == "blocked":
            blocked_ids.append(label)
        if isinstance(item, dict) and "next_review_due" in item:
            next_due = parse_date(item.get("next_review_due"))
            if next_due is not None and cycle_date is not None and next_due < cycle_date:
                overdue_ids.append(label)

    _check_third_party(section, ledger, checks)

    passed = sum(1 for item in checks if item["status"] == "pass")
    failed = sum(1 for item in checks if item["status"] == "fail")
    completeness = round(passed / (passed + failed), 6) if (passed + failed) else 0.0
    result = report("review", ledger_path, checks)
    result.update(
        {
            "cycle_id": ledger.get("cycle_id"),
            "items": out_items,
            "overdue": overdue_ids,
            "blocked": blocked_ids,
            "completeness": completeness,
        }
    )
    return result
