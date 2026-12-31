"""content_safety：内容安全分类清单与人工复核检查（教学类别，不是平台违禁清单）。

校验类别合法性、严重度、决策、人工复核、复核人、原因、证据；高风险或 requires_human_review
必须人工复核；注入疑似类别不得自动允许。不是内容审核服务、不是真实审核结论。
空案例集 / 未知类别 / 高风险未复核 / 注入疑似自动放行 / 缺原因或证据 → fail 或 skip（按规则）。
"""

from __future__ import annotations

from typing import Any

from common import (
    CheckError,
    check,
    is_text,
    load_json,
    missing_fields,
    report,
    require_keys,
    require_section,
    skipped,
)

REQUIRED_CONTRACT_KEYS = [
    "required_taxonomy_fields",
    "allowed_severities",
    "required_case_fields",
    "allowed_decisions",
    "escalation_rule_fields",
]
REQUIRED_LIST_KEYS = [
    "required_taxonomy_fields",
    "allowed_severities",
    "required_case_fields",
    "allowed_decisions",
    "escalation_rule_fields",
]


def _validate_contract(contract: dict[str, Any]) -> dict[str, Any]:
    section = require_section(contract, "safety")
    require_keys(section, REQUIRED_CONTRACT_KEYS, "safety")
    for key in REQUIRED_LIST_KEYS:
        if not isinstance(section[key], list) or not section[key]:
            raise CheckError(f"契约 safety.{key} 必须是非空列表")
    return section


def _validate_taxonomy(taxonomy: dict[str, Any], section: dict[str, Any]) -> tuple[dict[str, dict], list[str]]:
    errors: list[str] = []
    raw = taxonomy.get("categories")
    if not isinstance(raw, list) or not raw:
        raise CheckError("教学类别夹具缺少 categories 列表或为空")
    allowed_sev = set(section["allowed_severities"])
    by_id: dict[str, dict] = {}
    for index, category in enumerate(raw, start=1):
        if not isinstance(category, dict):
            errors.append(f"第 {index} 个类别不是对象")
            continue
        absent = missing_fields(category, section["required_taxonomy_fields"])
        if absent:
            errors.append(f"第 {index} 个类别缺字段：{', '.join(absent)}")
            continue
        category_id = category["category_id"]
        if category_id in by_id:
            errors.append(f"类别 id 重复：{category_id}")
            continue
        if category["default_severity"] not in allowed_sev:
            errors.append(f"类别 {category_id} 的 default_severity 不在允许值内：{category['default_severity']!r}")
        if not isinstance(category["requires_human_review"], bool):
            errors.append(f"类别 {category_id} 的 requires_human_review 必须是布尔值")
        by_id[str(category_id)] = category
    return by_id, errors


def _case_check(
    case: Any,
    taxonomy: dict[str, dict],
    section: dict[str, Any],
    human_review_severities: set[str],
    injection_categories: set[str],
) -> tuple[str, list[str], str]:
    findings: list[str] = []
    if not isinstance(case, dict):
        return "case?", ["案例不是对象"], "fail"
    case_id = case.get("case_id")
    label = str(case_id) if is_text(case_id) else "case?"

    absent = missing_fields(case, section["required_case_fields"])
    if case.get("human_reviewed") is not True:
        absent = [field for field in absent if field != "reviewer"]
    if absent:
        findings.append(f"缺字段：{', '.join(absent)}")

    category = case.get("category")
    category_def: dict | None = None
    if is_text(category):
        category_def = taxonomy.get(category)
        if category_def is None:
            findings.append(f"未知类别：{category!r}（不在教学 taxonomy 内）")
    severity = case.get("severity")
    allowed_sev = set(section["allowed_severities"])
    if severity is not None:
        if not is_text(severity) or severity not in allowed_sev:
            findings.append(f"严重度不在允许值内：{severity!r}")
    elif category_def is not None:
        severity = category_def["default_severity"]

    decision = case.get("decision")
    allowed_decisions = set(section["allowed_decisions"])
    if is_text(decision) and decision not in allowed_decisions:
        findings.append(f"决策不在允许值内：{decision!r}")

    requires_review = severity in human_review_severities if is_text(severity) else False
    if category_def is not None and category_def.get("requires_human_review") is True:
        requires_review = True
    if requires_review and case.get("human_reviewed") is not True:
        findings.append(f"严重度 {severity} 或类别要求人工复核，但 human_reviewed 不为 true")
    if case.get("human_reviewed") is True and not is_text(case.get("reviewer")):
        findings.append("已人工复核但缺 reviewer")

    if is_text(category) and category in injection_categories:
        if decision == "allow":
            findings.append("注入疑似类别被自动允许（应拦截或转人工）")

    if requires_review and decision == "allow":
        findings.append("要求人工复核的案例结论为 allow，需人工复核后才可放行")
    if decision in ("block", "escalate") and not is_text(case.get("reason")):
        findings.append("拦截或转人工必须写 reason")
    if not is_text(case.get("evidence_ref")):
        findings.append("缺证据引用 evidence_ref")

    status = "fail" if findings else "pass"
    return label, findings, status


def run_safety(
    cases_path: str,
    taxonomy_path: str,
    contract: dict[str, Any],
) -> dict[str, Any]:
    section = _validate_contract(contract)
    taxonomy_doc = load_json(taxonomy_path, "教学类别夹具")
    taxonomy, taxonomy_errors = _validate_taxonomy(taxonomy_doc, section)
    if taxonomy_errors:
        raise CheckError("教学类别夹具无效：" + "; ".join(taxonomy_errors))

    cases_doc = load_json(cases_path, "内容安全案例清单")
    cases = cases_doc.get("cases")
    if not isinstance(cases, list):
        raise CheckError("内容安全案例清单缺少 cases 列表")

    rules = cases_doc.get("escalation_rules")
    if rules is not None and not isinstance(rules, dict):
        raise CheckError("内容安全案例清单 escalation_rules 必须是对象")
    rules = rules or {}
    human_review_severities = set(rules.get("human_review_severities", []))
    injection_categories = set(rules.get("injection_categories", []))

    if not cases:
        result = report("safety", cases_path, [skipped("cases", "内容安全案例清单为空，无案例可检查")])
        result["cases"] = []
        result["summary"] = {"total": 0, "by_decision": {}, "by_category": {}}
        return result

    checks: list[dict[str, Any]] = []
    out_cases: list[dict[str, Any]] = []
    by_decision: dict[str, int] = {}
    by_category: dict[str, int] = {}
    for index, case in enumerate(cases, start=1):
        label, findings, status = _case_check(case, taxonomy, section, human_review_severities, injection_categories)
        check_id = f"case:{label}" if label != "case?" else f"case:{index}"
        detail = "; ".join(findings) if findings else "类别、决策、复核与证据齐全"
        checks.append(check(status, check_id, detail))
        out_case = dict(case) if isinstance(case, dict) else {"raw": case}
        out_case["case_id"] = label
        out_case["findings"] = findings
        out_case["status"] = status
        out_cases.append(out_case)
        if isinstance(case, dict):
            decision_key = str(case.get("decision"))
            by_decision[decision_key] = by_decision.get(decision_key, 0) + 1
            category_key = str(case.get("category"))
            by_category[category_key] = by_category.get(category_key, 0) + 1

    result = report("safety", cases_path, checks)
    result["cases"] = out_cases
    result["summary"] = {
        "total": len(cases),
        "by_decision": by_decision,
        "by_category": by_category,
        "note": "仅测试夹具计数，不是业务读数",
    }
    result["taxonomy_source"] = str(taxonomy_path)
    return result
