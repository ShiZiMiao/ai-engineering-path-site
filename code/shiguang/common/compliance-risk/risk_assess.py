"""risk_assess：风险评估评分、缓解、责任人、残余风险与复核日期检查。

评分范围、公式、分档阈值、复核开关全部来自夹具显式给出的 scoring，契约不内置通用阈值；
不宣称通用风险方法论、不提供法律风险定论。
`pending_legal_review` 记 `skip` 并写原因（不算通过）；高风险缺缓解/责任人/验证、残余风险高于原风险、
评分与公式不符、缺复核日期 → fail；缺评分配置/非法分值 → 退出 2；空清单 → skip 写原因。
"""

from __future__ import annotations

from typing import Any

from common import (
    CheckError,
    check,
    is_number,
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
    "required_assessment_fields",
    "required_scoring_fields",
    "required_item_fields",
    "mitigation_fields",
    "legal_review_status",
]
REQUIRED_LIST_KEYS = [
    "required_assessment_fields",
    "required_scoring_fields",
    "required_item_fields",
    "mitigation_fields",
    "legal_review_status",
]
SUPPORTED_FORMULAS = {"likelihood*impact"}


def _validate_contract(contract: dict[str, Any]) -> dict[str, Any]:
    section = require_section(contract, "risk")
    require_keys(section, REQUIRED_CONTRACT_KEYS, "risk")
    for key in REQUIRED_LIST_KEYS:
        if not isinstance(section[key], list) or not section[key]:
            raise CheckError(f"契约 risk.{key} 必须是非空列表")
    for status in ("not_required", "completed", "pending_legal_review"):
        if status not in section["legal_review_status"]:
            raise CheckError(f"契约 risk.legal_review_status 必须含 {status}")
    return section


def _validate_scoring(scoring: Any, section: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(scoring, dict):
        raise CheckError("风险评估缺少 scoring（评分范围/公式/阈值须由夹具显式给出，契约不内置）")
    absent = missing_fields(scoring, section["required_scoring_fields"])
    if absent:
        raise CheckError(f"scoring 缺字段：{', '.join(absent)}")
    scale_min, scale_max = scoring["scale_min"], scoring["scale_max"]
    for name, value in (("scale_min", scale_min), ("scale_max", scale_max)):
        if not is_number(value) or int(value) != value:
            raise CheckError(f"scoring.{name} 必须是整数")
    if scale_min >= scale_max:
        raise CheckError("scoring.scale_min 必须小于 scale_max")
    formula = scoring["score_formula"]
    if formula not in SUPPORTED_FORMULAS:
        raise CheckError(f"scoring.score_formula 只支持显式声明的 {sorted(SUPPORTED_FORMULAS)}：{formula!r}")
    for name in ("high_threshold", "residual_high_threshold"):
        value = scoring[name]
        if not is_number(value):
            raise CheckError(f"scoring.{name} 必须是数字")
        if not (scale_min * scale_min <= value <= scale_max * scale_max):
            raise CheckError(f"scoring.{name} 超出评分可能范围")
    if not isinstance(scoring["review_required"], bool):
        raise CheckError("scoring.review_required 必须是布尔值")
    return scoring


def _require_scale_value(value: Any, scoring: dict[str, Any], label: str) -> int:
    if not is_number(value) or int(value) != value:
        raise CheckError(f"{label} 必须是整数：{value!r}")
    number = int(value)
    if number < scoring["scale_min"] or number > scoring["scale_max"]:
        raise CheckError(f"{label}={number} 超出 scoring 范围 {scoring['scale_min']}–{scoring['scale_max']}")
    return number


def _mitigation_errors(mitigations: Any, fields: list[str], high: bool) -> list[str]:
    errors: list[str] = []
    if not isinstance(mitigations, list):
        return ["mitigations 必须是列表"]
    if high and not mitigations:
        return ["高风险缺少缓解措施 mitigations"]
    for index, mitigation in enumerate(mitigations, start=1):
        if not isinstance(mitigation, dict):
            errors.append(f"第 {index} 条缓解不是对象")
            continue
        absent = missing_fields(mitigation, fields)
        if absent:
            errors.append(f"第 {index} 条缓解缺字段：{', '.join(absent)}")
    return errors


def _check_item(
    item: Any,
    index: int,
    section: dict[str, Any],
    scoring: dict[str, Any],
) -> tuple[str, dict[str, Any]]:
    if not isinstance(item, dict):
        return f"risk:{index}", {
            "risk_id": f"risk:{index}",
            "score": None,
            "level": "low",
            "residual_score": None,
            "residual_level": "low",
            "legal_review": None,
            "findings": ["条目不是对象"],
            "status": "fail",
        }
    risk_id = item.get("risk_id")
    label = str(risk_id) if is_text(risk_id) else "item?"
    check_id = f"risk:{label}" if label != "item?" else f"risk:{index}"
    findings: list[str] = []

    missing = missing_fields(item, section["required_item_fields"])
    if missing:
        findings.append(f"缺字段：{', '.join(missing)}")

    likelihood = _require_scale_value(item.get("likelihood"), scoring, "likelihood")
    impact = _require_scale_value(item.get("impact"), scoring, "impact")
    residual_likelihood = _require_scale_value(item.get("residual_likelihood"), scoring, "residual_likelihood")
    residual_impact = _require_scale_value(item.get("residual_impact"), scoring, "residual_impact")
    score = likelihood * impact
    residual_score = residual_likelihood * residual_impact

    declared_score = item.get("score")
    if declared_score is not None and declared_score != score:
        findings.append(f"score={declared_score!r} 与 {scoring['score_formula']} 计算值 {score} 不符")
    declared_residual = item.get("residual_score")
    if declared_residual is not None and declared_residual != residual_score:
        findings.append(
            f"residual_score={declared_residual!r} 与 {scoring['score_formula']} 计算值 {residual_score} 不符"
        )

    high = score >= scoring["high_threshold"]
    residual_high = residual_score >= scoring["residual_high_threshold"]
    if residual_score > score:
        findings.append(f"残余风险 {residual_score} 高于原风险 {score}")

    findings += _mitigation_errors(item.get("mitigations"), section["mitigation_fields"], high)

    review_date = parse_date(item.get("review_date"))
    if review_date is None and "review_date" not in missing:
        findings.append(f"review_date 不是 YYYY-MM-DD：{item.get('review_date')!r}")
    if (high or (scoring["review_required"] and residual_high)) and review_date is None:
        findings.append("高风险缺有效复核日期 review_date")
    if high:
        if not is_text(item.get("owner")):
            findings.append("高风险缺责任人 owner")
        mitigations = item.get("mitigations")
        if not isinstance(mitigations, list) or not any(
            is_text(m.get("verification")) for m in mitigations if isinstance(m, dict)
        ):
            findings.append("高风险缓解缺验证 verification")

    legal = item.get("legal_review")
    allowed_legal = set(section["legal_review_status"])
    if legal is not None and (not is_text(legal) or legal not in allowed_legal):
        findings.append(f"legal_review 状态不在允许值内：{legal!r}")
    if legal == "pending_legal_review" and parse_date(item.get("legal_review_due")) is None:
        findings.append("待法务确认项缺有效到期日 legal_review_due")

    out_item = dict(item)
    out_item.update(
        {
            "risk_id": label,
            "score": score,
            "level": "high" if high else "low",
            "residual_score": residual_score,
            "residual_level": "high" if residual_high else "low",
            "findings": findings,
            "status": "fail" if findings else "pass",
            "legal_review": legal,
        }
    )
    return check_id, out_item


def run_risk(assessment_path: str, contract: dict[str, Any]) -> dict[str, Any]:
    section = _validate_contract(contract)
    document = load_json(assessment_path, "风险评估夹具")
    if document.get("items") == []:
        result = report("risk", assessment_path, [skipped("items", "风险清单为空，无条目可评估")])
        result["items"] = []
        result["high_risks"] = []
        result["legal_review_skips"] = []
        result["scoring"] = document.get("scoring", {})
        result["assessment_id"] = document.get("assessment_id")
        return result
    absent = missing_fields(document, section["required_assessment_fields"])
    if absent:
        raise CheckError(f"风险评估夹具缺字段：{', '.join(absent)}")
    scoring = _validate_scoring(document["scoring"], section)
    items = document["items"]
    if not isinstance(items, list):
        raise CheckError("风险评估 items 必须是列表")

    if not items:
        result = report("risk", assessment_path, [skipped("items", "风险清单为空，无条目可评估")])
        result["items"] = []
        result["high_risks"] = []
        result["legal_review_skips"] = []
        result["scoring"] = scoring
        result["assessment_id"] = document.get("assessment_id")
        return result

    checks: list[dict[str, Any]] = []
    out_items: list[dict[str, Any]] = []
    high_risks: list[str] = []
    legal_skips: list[dict[str, Any]] = []

    for index, item in enumerate(items, start=1):
        check_id, out_item = _check_item(item, index, section, scoring)
        label = out_item["risk_id"]
        findings = out_item["findings"]
        if findings:
            checks.append(check("fail", check_id, "; ".join(findings)))
        elif out_item.get("legal_review") == "pending_legal_review":
            reason = "待法务确认，legal_review=pending_legal_review，跳过法律结论判定（skip 不算通过）"
            checks.append(skipped(check_id, reason))
            legal_skips.append(
                {
                    "risk_id": label,
                    "reason": reason,
                    "owner": out_item.get("owner"),
                    "due": out_item.get("legal_review_due"),
                }
            )
            out_item["status"] = "skip"
        else:
            checks.append(
                check(
                    "pass",
                    check_id,
                    f"score={out_item['score']} level={out_item['level']} "
                    f"residual={out_item['residual_score']} residual_level={out_item['residual_level']}",
                )
            )
        if out_item["level"] == "high":
            high_risks.append(label)
        out_items.append(out_item)

    result = report("risk", assessment_path, checks)
    result["items"] = out_items
    result["high_risks"] = high_risks
    result["legal_review_skips"] = legal_skips
    result["scoring"] = scoring
    result["assessment_id"] = document.get("assessment_id")
    return result
