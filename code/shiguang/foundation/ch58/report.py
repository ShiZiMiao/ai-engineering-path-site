"""一页实验报告骨架：只填证据与占位，不自动写结论。"""

from __future__ import annotations

from pathlib import Path

from common import ARCHIVE_DIR, PROJECTS, RESULTS_DIR, read_json


def _project_entry(payload: dict, project: str) -> dict:
    for entry in payload.get("projects", []):
        if entry.get("project") == project:
            return entry
    return {}


def _quality_table(quality: dict) -> str:
    checks = quality.get("checks", {})
    project = quality.get("project", "")
    lines = ["| 检查 | 读数 | 判定 |", "|---|---|---|"]
    duplicate = checks.get("duplicate", {})
    duplicate_note = duplicate.get("note", "")
    lines.append(
        "| 重复 | duplicate_rows={duplicate_rows}；near_pairs={near_duplicate_pairs} | {verdict}{note} |".format(
            duplicate_rows=duplicate.get("duplicate_rows", "n/a"),
            near_duplicate_pairs=duplicate.get("near_duplicate_pairs", "n/a"),
            verdict=duplicate.get("verdict", "n/a"),
            note=f"；{duplicate_note}" if duplicate_note else "",
        )
    )
    leakage = checks.get("leakage", {})
    lines.append(
        "| 泄漏 | leak_items={leak_items}；leak_texts={leak_texts} | {verdict} |".format(
            leak_items=leakage.get("leak_items", "n/a"),
            leak_texts=leakage.get("leak_texts", "n/a"),
            verdict=leakage.get("verdict", "n/a"),
        )
    )
    coverage = checks.get("coverage", {})
    if project == "p3":
        coverage_value = f"missing_in_test={coverage.get('missing_in_test', 'n/a')}"
    elif project == "diffusion":
        coverage_value = f"missing_in_train={coverage.get('missing_in_train', 'n/a')}"
    else:
        coverage_value = f"splits={coverage.get('splits', 'n/a')}"
    lines.append(
        "| 覆盖 | {value} | {verdict} |".format(
            value=coverage_value,
            verdict=coverage.get("verdict", "n/a"),
        )
    )
    agreement = checks.get("agreement", {})
    agreement_note = agreement.get("kappa_note", "")
    lines.append(
        "| 一致性 | raw={raw}；kappa={kappa} | {verdict}{note} |".format(
            raw=agreement.get("raw_agreement", "n/a"),
            kappa=agreement.get("kappa", "n/a"),
            verdict=agreement.get("status", "n/a"),
            note=f"；{agreement_note}" if agreement_note else "",
        )
    )
    license_check = checks.get("license", {})
    license_note = license_check.get("note", "")
    lines.append(
        "| 许可 | missing={missing}/{total} | {verdict}{note} |".format(
            missing=license_check.get("missing", "n/a"),
            total=license_check.get("total", "n/a"),
            verdict=license_check.get("verdict", "n/a"),
            note=f"；{license_note}" if license_note else "",
        )
    )
    return "\n".join(lines)


def _evidence_table(manifest: dict) -> str:
    lines = ["| 环节 | 状态 |", "|---|---|"]
    lines.append(f"| 已有 | {', '.join(manifest.get('present', [])) or '无'} |")
    lines.append(f"| 缺失 | {', '.join(manifest.get('missing', [])) or '无'} |")
    lines.append(f"| 不完整 | {', '.join(manifest.get('incomplete', [])) or '无'} |")
    return "\n".join(lines)


def _cost_table(cost: dict, project: str) -> str:
    lines = [
        "| 阶段 | 数值 | 单位 | 口径 | 来源 | 共享/额外 | 状态 |",
        "|---|---:|---|---|---|---|---|",
    ]
    for entry in _project_entry(cost, project).get("entries", []):
        shared = entry.get("shared") == "yes"
        extra = entry.get("extra") == "yes"
        if shared and extra:
            shared_extra = "共享+额外"
        elif shared:
            shared_extra = "共享"
        elif extra:
            shared_extra = "额外"
        else:
            shared_extra = "—"
        lines.append(
            "| {stage} | {value} | {unit} | {basis} | {source} | {shared_extra} | {status} |".format(
                stage=entry.get("stage"),
                value=entry.get("value"),
                unit=entry.get("unit"),
                basis=entry.get("basis"),
                source=entry.get("source") or "—",
                shared_extra=shared_extra,
                status=entry.get("status"),
            )
        )
    return "\n".join(lines)


def _claims_table(claims: dict, project: str) -> str:
    lines = [
        "| claim_id | 结论 | 强度 | 证据位置 | 限定 | 不能说什么 | 状态 |",
        "|---|---|---|---|---|---|---|",
    ]
    for claim in _project_entry(claims, project).get("claims", []):
        sources = ", ".join(claim.get("source_files", [])) or "—"
        metric_file = claim.get("metric_file")
        metric_key = claim.get("metric_key")
        split = claim.get("split")
        metric = f"{metric_file}#{metric_key}@{split}" if metric_file and metric_key else "—"
        evidence = f"{sources}；{metric}"
        scope = claim.get("scope") or "—"
        warnings = claim.get("warnings", [])
        if warnings:
            scope = f"{scope}；警告：{'；'.join(warnings)}"
        lines.append(
            "| {claim_id} | {text} | {supported} | {evidence} | {scope} | <待人工填写> | {status} |".format(
                claim_id=claim.get("claim_id"),
                text=claim.get("text"),
                supported=claim.get("supported_level"),
                evidence=evidence,
                scope=scope,
                status=claim.get("status"),
            )
        )
    return "\n".join(lines)


def _unverified(manifest: dict, claims: dict, project: str) -> list[str]:
    items = list(manifest.get("missing", [])) + list(manifest.get("incomplete", []))
    for claim in _project_entry(claims, project).get("claims", []):
        for missing in claim.get("missing", []):
            items.append(f"{claim.get('claim_id')}: {missing}")
    seen: list[str] = []
    for item in items:
        if item not in seen:
            seen.append(item)
    return seen or ["无（仍需人工确认切片与外部效度）"]


def run_report(
    project: str,
    archive_dir: Path = ARCHIVE_DIR,
    results_dir: Path = RESULTS_DIR,
) -> Path:
    """生成 ``results/REPORT-<project>.md``；不写结论，只填证据与占位。"""
    if project not in PROJECTS:
        raise ValueError(f"unknown project: {project}")
    manifest = read_json(results_dir / "manifest.json")
    quality = read_json(results_dir / "quality.json")
    cost = read_json(results_dir / "cost.json")
    claims = read_json(results_dir / "claims.json")

    manifest_entry = _project_entry(manifest, project)
    quality_entry = _project_entry(quality, project)
    rate = cost.get("rate_status", {})
    rate_line = (
        f"费率：{rate.get('status', '未配置费率')}（不显示金额）"
        if rate.get("status") != "已配置（读者自填）"
        else "费率：已配置（读者自填）；本报告仍不写金额"
    )

    text = f"""# 实验复盘报告：{project}

> 本报告由 `report` 生成骨架；结论、限定与“不能说什么”需人工填写。
> `<待人工填写>` 处不得留空提交；缺失证据保留在“未验证”。

## 1. 问题与协议

- 目标：<待人工填写>
- 数据版本：<待人工填写；见 DATA_CARD.md>
- 主指标：<待人工填写；见 metrics>
- 决策规则：<待人工填写>

## 2. 数据与质量

{_quality_table(quality_entry)}

## 3. 证据链

{_evidence_table(manifest_entry)}

## 4. 成本账

{_cost_table(cost, project)}

{rate_line}

## 5. 可信结论清单

{_claims_table(claims, project)}

## 6. 未验证

{chr(10).join(f"- {item}" for item in _unverified(manifest_entry, claims, project))}

## 7. 复跑

- 命令（PowerShell 5.1 兼容）：`python main.py archive; python main.py inventory; python main.py quality; python main.py cost; python main.py claims`
- 运行记录：`archive/{project}/run.json`
- 本章审计器不重训模型、不调用 API；读数只对本档案成立。
"""
    path = results_dir / f"REPORT-{project}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path
