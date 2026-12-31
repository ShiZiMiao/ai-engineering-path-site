"""部署形态选型对照：按 SLA、负载形状、显存预算、数据合规、运维能力给出形态、量化选项与前提风险。

规则全部来自契约（选择顺序、各形态适用条件、量化字节数），不内置价格、模型名或厂商结论。
量化/切小模型选项一律标 quality_gate: required，并回链“评测协议与回归门禁”。
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from common import (
    CheckError,
    check,
    is_number,
    load_json,
    report,
    require_keys,
    require_section,
    skipped,
)

FORM_FIELDS = (
    "applicable_load_shapes",
    "applicable_sla",
    "min_ops_capacity",
    "allowed_sensitivities",
    "engine_categories",
    "preconditions",
    "risks",
)


def _select_rules(contract: dict[str, Any]) -> dict[str, Any]:
    sec = require_section(contract, "select")
    require_keys(
        sec,
        [
            "required_scenario_fields",
            "decision_order",
            "forms",
            "form_fallback_order",
            "form_compliance_rule",
            "selection_rules",
            "quantization_options",
            "quality_gate_required_for",
            "quality_gate_ref",
            "quality_gate_evidence_field",
            "baseline_quantization",
        ],
        "select",
    )
    for key in ("required_scenario_fields", "decision_order", "form_fallback_order", "quality_gate_required_for"):
        value = sec[key]
        if not isinstance(value, list) or not value or any(not isinstance(item, str) for item in value):
            raise CheckError(f"契约 select.{key} 必须是非空字符串列表")
    forms = sec["forms"]
    if not isinstance(forms, dict) or not forms:
        raise CheckError("契约 select.forms 必须是非空对象")
    for form_name, form in forms.items():
        if not isinstance(form, dict):
            raise CheckError(f"契约 select.forms.{form_name} 必须是对象")
        missing = [field for field in FORM_FIELDS if field not in form]
        if missing:
            raise CheckError(f"契约 select.forms.{form_name} 缺少字段：{', '.join(missing)}")
    fallback = sec["form_fallback_order"]
    unknown = [name for name in fallback if name not in forms]
    if unknown:
        raise CheckError(f"契约 select.form_fallback_order 含未定义形态：{', '.join(unknown)}")
    rules = sec["selection_rules"]
    if not isinstance(rules, list) or not rules:
        raise CheckError("契约 select.selection_rules 必须是非空列表")
    for index, rule in enumerate(rules):
        if not isinstance(rule, dict) or "id" not in rule or "prefer" not in rule:
            raise CheckError(f"契约 select.selection_rules[{index}] 需含 id/prefer/when")
        if rule["prefer"] not in forms:
            raise CheckError(f"契约 select.selection_rules[{index}].prefer={rule['prefer']!r} 未定义形态")
        if "when" not in rule or not isinstance(rule["when"], dict):
            raise CheckError(f"契约 select.selection_rules[{index}] 缺少 when 对象")
    options = sec["quantization_options"]
    if not isinstance(options, list) or not options:
        raise CheckError("契约 select.quantization_options 必须是非空列表")
    for index, option in enumerate(options):
        if not isinstance(option, dict) or "quantization" not in option or "weight_bytes_per_param" not in option:
            raise CheckError(f"契约 select.quantization_options[{index}] 需含 quantization/weight_bytes_per_param")
        if not is_number(option["weight_bytes_per_param"]) or option["weight_bytes_per_param"] <= 0:
            raise CheckError(f"契约 select.quantization_options[{index}].weight_bytes_per_param 必须是正数")
    if sec["baseline_quantization"] not in [str(item["quantization"]) for item in options]:
        raise CheckError("契约 select.baseline_quantization 不在 quantization_options 中")
    compliance = sec["form_compliance_rule"]
    if not isinstance(compliance, dict) or not compliance:
        raise CheckError("契约 select.form_compliance_rule 必须是非空对象")
    return sec


def _ordered_ops(ops_levels: list[str]) -> dict[str, int]:
    return {name: index for index, name in enumerate(ops_levels)}


def _when_matches(when: dict[str, Any], scenario: dict[str, Any]) -> bool:
    for field, allowed in when.items():
        if not isinstance(allowed, list):
            raise CheckError(f"契约 select.selection_rules.when.{field} 必须是列表")
        if scenario.get(field) not in allowed:
            return False
    return True


def _eligible_forms(
    scenario: dict[str, Any],
    candidate_forms: list[str],
    rules: dict[str, Any],
    ops_levels: dict[str, int],
) -> tuple[list[str], list[dict[str, str]]]:
    forms = rules["forms"]
    compliance = rules["form_compliance_rule"]
    eligible: list[str] = []
    rejected: list[dict[str, str]] = []
    for form_name in candidate_forms:
        form = forms[form_name]
        problems: list[str] = []
        if scenario.get("load_shape") not in form["applicable_load_shapes"]:
            problems.append(f"负载形状 {scenario.get('load_shape')!r} 不在适用范围")
        if scenario.get("sla_latency") not in form["applicable_sla"]:
            problems.append(f"SLA {scenario.get('sla_latency')!r} 不在适用范围")
        min_ops = form["min_ops_capacity"]
        if min_ops not in ops_levels:
            raise CheckError(f"契约 select.forms.{form_name}.min_ops_capacity={min_ops!r} 未在 ops_levels 定义")
        if scenario.get("ops_capacity") not in ops_levels:
            problems.append(f"运维能力 {scenario.get('ops_capacity')!r} 未知")
        elif ops_levels[str(scenario["ops_capacity"])] < ops_levels[str(min_ops)]:
            problems.append(f"运维能力 {scenario.get('ops_capacity')} 低于所需 {min_ops}")
        if scenario.get("data_sensitivity") not in form["allowed_sensitivities"]:
            problems.append(f"数据敏感度 {scenario.get('data_sensitivity')!r} 不允许该形态")
        if form_name in compliance and compliance[form_name]:
            rule = compliance[form_name]
            allow_sensitivities = rule.get("allowed_sensitivities")
            if isinstance(allow_sensitivities, list) and scenario.get("data_sensitivity") not in allow_sensitivities:
                problems.append(f"合规规则不允许 {scenario.get('data_sensitivity')!r} 数据进入 {form_name}")
        if problems:
            rejected.append({"form": form_name, "reason": "；".join(problems)})
        else:
            eligible.append(form_name)
    return eligible, rejected


def _choose_quantization(
    scenario: dict[str, Any],
    rules: dict[str, Any],
) -> tuple[dict[str, Any], list[str]]:
    """按权重显存粗算选量化选项：权重显存 GB = 参数量(B) × 每参数字节。"""
    options = rules["quantization_options"]
    option_by_name = {str(item["quantization"]): item for item in options}
    baseline_name = str(rules["baseline_quantization"])
    baseline = option_by_name[baseline_name]
    risks: list[str] = []
    params_b = scenario.get("model_params_b")
    budget_gb = scenario.get("gpu_budget_gb")

    if params_b is None:
        return (
            {
                "quantization": "unspecified",
                "status": "skip",
                "reason": "场景未提供 model_params_b，无法按显存预算给出量化选项",
                "weight_memory_gb_example": None,
            },
            ["缺少参数量与显存预算时，量化选项需先测权重显存再定"],
        )
    if not is_number(params_b) or params_b <= 0:
        raise CheckError(f"场景 {scenario.get('scenario_id')!r} 的 model_params_b={params_b!r} 必须是正数")
    if budget_gb is not None and (not is_number(budget_gb) or budget_gb <= 0):
        raise CheckError(f"场景 {scenario.get('scenario_id')!r} 的 gpu_budget_gb={budget_gb!r} 必须是正数或 null")

    def memory_gb(option: dict[str, Any]) -> float:
        return float(params_b) * float(option["weight_bytes_per_param"])

    base_memory = memory_gb(baseline)
    if budget_gb is None:
        return (
            {
                "quantization": baseline_name,
                "status": "ok",
                "weight_memory_gb_example": round(base_memory, 2),
                "reason": "未给显存预算，按基线精度估算权重显存；不是实测",
            },
            ["未给显存预算时按基线精度估算；KV Cache 与激活另计"],
        )

    if base_memory <= float(budget_gb):
        return (
            {
                "quantization": baseline_name,
                "status": "ok",
                "weight_memory_gb_example": round(base_memory, 2),
                "reason": f"基线权重显存 {base_memory:g}GB <= 预算 {budget_gb}GB（示例粗算，非实测）",
            },
            risks,
        )

    # 基线放不下：按契约顺序尝试更省的选项
    for option in options:
        name = str(option["quantization"])
        if name == baseline_name:
            continue
        memory = memory_gb(option)
        if memory <= float(budget_gb):
            if name in [str(item) for item in rules["quality_gate_required_for"]]:
                risks.append(f"{name} 量化有质量风险，上线前必须按评测协议复验并接回归门禁")
            return (
                {
                    "quantization": name,
                    "status": "ok",
                    "weight_memory_gb_example": round(memory, 2),
                    "reason": (
                        f"基线权重显存 {base_memory:g}GB > 预算 {budget_gb}GB；"
                        f"{name} 权重显存 {memory:g}GB <= 预算（示例粗算，非实测）"
                    ),
                },
                risks,
            )
    cheapest = min(options, key=lambda item: float(item["weight_bytes_per_param"]))
    risks.append("最省的量化选项仍超出显存预算：需要更多卡、切更小模型或调整场景；量化/切小模型上线前必须过回归门禁")
    return (
        {
            "quantization": str(cheapest["quantization"]),
            "status": "ok",
            "weight_memory_gb_example": round(memory_gb(cheapest), 2),
            "reason": (
                f"所有选项均超出预算 {budget_gb}GB；{cheapest['quantization']} 权重显存 "
                f"{memory_gb(cheapest):g}GB 仍超预算（示例粗算，非实测）"
            ),
        },
        risks,
    )


def run_select(scenarios_path: str | Path, contract: dict[str, Any]) -> dict[str, Any]:
    rules = _select_rules(contract)
    data = load_json(scenarios_path, "选型场景夹具")
    scenarios = data.get("scenarios")
    if not isinstance(scenarios, list) or not scenarios:
        raise CheckError("选型场景夹具缺少非空 scenarios 列表")
    ops_levels_raw = data.get("ops_levels")
    if (
        not isinstance(ops_levels_raw, list)
        or not ops_levels_raw
        or any(not isinstance(item, str) for item in ops_levels_raw)
    ):
        raise CheckError("选型场景夹具缺少 ops_levels 列表")
    ops_levels = _ordered_ops([str(item) for item in ops_levels_raw])

    required_fields = [str(item) for item in rules["required_scenario_fields"]]
    form_names = list(rules["forms"].keys())
    quality_required = [str(item) for item in rules["quality_gate_required_for"]]
    gate_ref = str(rules["quality_gate_ref"])

    checks: list[dict[str, Any]] = []
    results: list[dict[str, Any]] = []
    for index, scenario in enumerate(scenarios):
        if not isinstance(scenario, dict):
            raise CheckError(f"scenarios[{index}] 必须是对象")
        scenario_id = str(scenario.get("scenario_id") or f"scenario-{index + 1}")
        missing = [field for field in required_fields if field not in scenario]
        if missing:
            results.append(
                {
                    "scenario_id": scenario_id,
                    "status": "skip",
                    "reason": f"场景字段不全，缺少：{', '.join(missing)}",
                }
            )
            checks.append(skipped(f"scenario:{scenario_id}", f"场景字段不全，缺少：{', '.join(missing)}"))
            continue

        allowed_forms = scenario.get("allowed_forms")
        if not isinstance(allowed_forms, list) or not allowed_forms:
            raise CheckError(f"场景 {scenario_id!r} 的 allowed_forms 必须是非空列表")
        unknown_forms = [name for name in allowed_forms if name not in form_names]
        if unknown_forms:
            raise CheckError(f"场景 {scenario_id!r} 的 allowed_forms 含未知形态：{', '.join(unknown_forms)}")

        candidate_forms = [name for name in form_names if name in allowed_forms]
        eligible, rejected = _eligible_forms(scenario, candidate_forms, rules, ops_levels)
        if not eligible:
            reason = "允许的形态均不满足当前场景约束：" + "；".join(
                f"{item['form']}({item['reason']})" for item in rejected
            )
            results.append(
                {
                    "scenario_id": scenario_id,
                    "status": "skip",
                    "reason": reason,
                    "rejected_forms": rejected,
                }
            )
            checks.append(skipped(f"scenario:{scenario_id}", reason))
            continue

        chosen_form: str | None = None
        matched_rule: str | None = None
        for rule in rules["selection_rules"]:
            if _when_matches(rule["when"], scenario) and rule["prefer"] in eligible:
                chosen_form = str(rule["prefer"])
                matched_rule = str(rule["id"])
                break
        decision_basis = "selection_rule"
        if chosen_form is None:
            for name in rules["form_fallback_order"]:
                if name in eligible:
                    chosen_form = name
                    break
            decision_basis = "fallback_order"
        if chosen_form is None:
            reason = "没有可用的形态可匹配当前场景"
            results.append({"scenario_id": scenario_id, "status": "skip", "reason": reason})
            checks.append(skipped(f"scenario:{scenario_id}", reason))
            continue

        form = rules["forms"][chosen_form]
        if chosen_form == "managed_api":
            quant_info: dict[str, Any] = {
                "quantization": "not_applicable",
                "status": "skip",
                "reason": "托管 API 的模型实现由供应商决定，量化不在自选范围；供应商版本变化需按评测协议复测",
                "weight_memory_gb_example": None,
            }
            quant_risks = ["供应商模型/版本变化可能让质量回退，需重跑回归门禁"]
        else:
            quant_info, quant_risks = _choose_quantization(scenario, rules)
        quant_name = str(quant_info["quantization"])
        quality_gate = "required" if quant_name in quality_required else "not_required_by_quantization_choice"
        risk_list = [*form["risks"], *quant_risks]
        if quality_gate == "required":
            risk_list.append(f"量化版本上线前必须按评测协议复验并接入回归门禁（{gate_ref}）")

        results.append(
            {
                "scenario_id": scenario_id,
                "status": "ok",
                "recommended_form": chosen_form,
                "form_label": form.get("label", chosen_form),
                "decision_basis": decision_basis,
                "matched_rule": matched_rule,
                "eligible_forms": eligible,
                "rejected_forms": rejected,
                "engine_categories": form["engine_categories"],
                "quantization": quant_info,
                "quality_gate": quality_gate,
                "quality_gate_ref": gate_ref if quality_gate == "required" else None,
                "quality_gate_evidence_field": rules["quality_gate_evidence_field"],
                "preconditions": form["preconditions"],
                "risks": risk_list,
                "decision_order": rules["decision_order"],
            }
        )
        checks.append(
            check(
                "pass",
                f"scenario:{scenario_id}",
                detail=(
                    f"选择 {chosen_form}（依据 {decision_basis}"
                    f"{'=' + matched_rule if matched_rule else ''}）；量化 {quant_name}；"
                    f"quality_gate={quality_gate}"
                ),
            )
        )

    result = report("select", scenarios_path, checks)
    result.update(
        {
            "decision_order": rules["decision_order"],
            "scenarios": results,
            "quality_gate_ref": gate_ref,
            "quality_gate_required_for": quality_required,
        }
    )
    return result
