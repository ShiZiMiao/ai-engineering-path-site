"""gate：数据卡、模型卡、评测门、模型能力回归评测门、复现清单与版本关联校验。

只校验门禁记录与工件完整性：不重跑评测、不计算模型指标。
回归门状态为 skip/missing/fail 一律阻断；版本指针不一致 → fail；
缺必需段/字段 → fail；缺可选说明段 → skip 写原因。不内置任何默认阈值或 seed。
"""

from __future__ import annotations

from typing import Any

from common import (
    CheckError,
    check,
    is_number,
    is_text,
    load_json,
    report,
    require_keys,
    require_section,
    skipped,
)

REQUIRED_CONTRACT_KEYS = [
    "required_sections",
    "sections",
    "allowed_gate_status",
    "blocking_gate_status",
    "version_linkage_fields",
    "optional_sections",
    "placeholder_values",
]
REQUIRED_SECTION_NAMES = ["data_card", "model_card", "eval_gate", "regression_gate", "repro_manifest"]


def _validate_contract(contract: dict[str, Any]) -> dict[str, Any]:
    section = require_section(contract, "gate")
    require_keys(section, REQUIRED_CONTRACT_KEYS, "gate")
    missing = [name for name in REQUIRED_SECTION_NAMES if name not in section["required_sections"]]
    if missing:
        raise CheckError(f"契约 gate.required_sections 缺少：{', '.join(missing)}")
    sections = section["sections"]
    if not isinstance(sections, dict):
        raise CheckError("契约 gate.sections 必须是对象")
    for name in REQUIRED_SECTION_NAMES:
        if name not in sections or not isinstance(sections[name].get("required_fields"), list):
            raise CheckError(f"契约 gate.sections.{name} 缺少 required_fields")
    if "pass" not in section["allowed_gate_status"]:
        raise CheckError("契约 gate.allowed_gate_status 必须含 pass")
    for status in ("skip", "missing", "fail"):
        if status not in section["blocking_gate_status"]:
            raise CheckError(f"契约 gate.blocking_gate_status 必须含 {status}")
    return section


def _missing_fields(data: Any, required: list[str]) -> list[str]:
    if not isinstance(data, dict):
        return list(required)
    missing = [field for field in required if field not in data or data[field] in (None, "", [])]
    return missing


def _is_placeholder(value: Any, placeholders: list[str]) -> bool:
    return is_text(value) and value.strip() in placeholders


def run_gate(bundle_path: str, contract: dict[str, Any]) -> dict[str, Any]:
    section = _validate_contract(contract)
    bundle = load_json(bundle_path, "MLOps 门禁夹具")
    checks: list[dict[str, Any]] = []
    placeholders = set(section["placeholder_values"])
    blocking = set(section["blocking_gate_status"])
    allowed_status = set(section["allowed_gate_status"])

    if "version" not in bundle or not isinstance(bundle["version"], dict):
        raise CheckError("门禁夹具缺少 version 段（版本关联字段所在对象）")

    failed_sections: list[str] = []
    # 必需段与字段
    for name in section["required_sections"]:
        required_fields = section["sections"][name]["required_fields"]
        data = bundle.get(name)
        if data is None:
            checks.append(check("fail", f"section:{name}", "缺必需段"))
            failed_sections.append(name)
            continue
        missing = _missing_fields(data, required_fields)
        if missing:
            checks.append(check("fail", f"section:{name}", f"缺字段：{', '.join(missing)}"))
            failed_sections.append(name)
            continue
        placeholders_found = [
            field
            for field in required_fields
            if isinstance(data.get(field), str) and data.get(field).strip() in placeholders
        ]
        if placeholders_found:
            checks.append(check("fail", f"section:{name}", f"占位值未填：{', '.join(placeholders_found)}"))
            failed_sections.append(name)
            continue
        checks.append(check("pass", f"section:{name}", "必需段与字段齐全"))

    # 可选段
    for name in section.get("optional_sections", []):
        data = bundle.get(name)
        if data is None:
            checks.append(skipped(f"optional:{name}", f"未提供可选段 {name}"))
        else:
            required_fields = section["sections"].get(name, {}).get("required_fields", [])
            missing = _missing_fields(data, required_fields) if required_fields else []
            if missing:
                checks.append(check("fail", f"optional:{name}", f"缺字段：{', '.join(missing)}"))
            else:
                checks.append(check("pass", f"optional:{name}", "可选段完整"))

    # 门禁状态
    for gate_name in ("eval_gate", "regression_gate"):
        data = bundle.get(gate_name)
        status = data.get("status") if isinstance(data, dict) else None
        if status not in allowed_status:
            checks.append(check("fail", f"status:{gate_name}", f"状态 {status!r} 不在允许值内"))
        elif status in blocking:
            checks.append(
                check(
                    "fail",
                    f"status:{gate_name}",
                    f"门禁状态为 {status}，阻断发布（只有 pass 才算通过）",
                )
            )
        else:
            checks.append(check("pass", f"status:{gate_name}", f"状态 {status}"))

    # 版本关联与一致性
    version = bundle["version"]
    linkage_fields = section["version_linkage_fields"]
    missing_version = [field for field in linkage_fields if field not in version or version[field] in (None, "")]
    if missing_version:
        checks.append(check("fail", "version_linkage", f"版本关联缺字段：{', '.join(missing_version)}"))
    else:
        checks.append(check("pass", "version_linkage", "版本关联字段齐全"))
    if not is_number(version.get("seed")):
        checks.append(check("fail", "version_linkage:seed", "version.seed 必须是数字"))
    if is_text(version.get("command")) and str(version["command"]).strip() in placeholders:
        checks.append(check("fail", "version_linkage:command", "version.command 是占位值"))
    if is_text(version.get("code_commit")) and str(version["code_commit"]).strip() in placeholders:
        checks.append(check("fail", "version_linkage:code_commit", "version.code_commit 是占位值"))

    data_card = bundle.get("data_card") if isinstance(bundle.get("data_card"), dict) else {}
    model_card = bundle.get("model_card") if isinstance(bundle.get("model_card"), dict) else {}
    eval_gate = bundle.get("eval_gate") if isinstance(bundle.get("eval_gate"), dict) else {}
    regression_gate = bundle.get("regression_gate") if isinstance(bundle.get("regression_gate"), dict) else {}

    consistency = [
        ("data_card.data_version == version.data_version", data_card.get("data_version"), version.get("data_version")),
        (
            "model_card.model_version == version.model_version",
            model_card.get("model_version"),
            version.get("model_version"),
        ),
        (
            "model_card.data_version == version.data_version",
            model_card.get("data_version"),
            version.get("data_version"),
        ),
        (
            "eval_gate.eval_set_version == version.eval_set_version",
            eval_gate.get("eval_set_version"),
            version.get("eval_set_version"),
        ),
        (
            "regression_gate.eval_set_version == version.eval_set_version",
            regression_gate.get("eval_set_version"),
            version.get("eval_set_version"),
        ),
        (
            "eval_gate.model_version == version.model_version",
            eval_gate.get("model_version"),
            version.get("model_version"),
        ),
        (
            "regression_gate.model_version == version.model_version",
            regression_gate.get("model_version"),
            version.get("model_version"),
        ),
    ]
    mismatches = []
    for label, left, right in consistency:
        if left in (None, "") or right in (None, ""):
            mismatches.append(f"{label}（缺值：{left!r} vs {right!r}）")
        elif left != right:
            mismatches.append(f"{label}（{left!r} != {right!r}）")
    if mismatches:
        checks.append(check("fail", "version_consistency", "; ".join(mismatches)))
    else:
        checks.append(check("pass", "version_consistency", "数据卡/模型卡/门禁与版本段指针一致"))

    if "repro_manifest" in bundle and isinstance(bundle["repro_manifest"], dict):
        manifest = bundle["repro_manifest"]
        manifest_checks = []
        for field in ("command", "result_path", "seed", "code_commit", "data_version"):
            if field == "seed":
                if manifest.get("seed") != version.get("seed"):
                    manifest_checks.append(
                        f"manifest.seed={manifest.get('seed')!r} != version.seed={version.get('seed')!r}"
                    )
            elif manifest.get(field) != version.get(field):
                manifest_checks.append(
                    f"manifest.{field}={manifest.get(field)!r} != version.{field}={version.get(field)!r}"
                )
        if manifest_checks:
            checks.append(check("fail", "repro_manifest_linkage", "; ".join(manifest_checks)))
        else:
            checks.append(check("pass", "repro_manifest_linkage", "复现清单与版本段一致"))

    result = report("gate", bundle_path, checks)
    result.update(
        {
            "sections_checked": list(section["required_sections"]),
            "failed_sections": failed_sections,
            "blocking_statuses": sorted(blocking),
            "gate_passed": result["status"] == "ok",
        }
    )
    return result
