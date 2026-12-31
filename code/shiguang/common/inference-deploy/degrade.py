"""降级阶梯决策：读阈值与当前观测，按契约 ladder 顺序输出触发的档位、恢复/回滚条件。

阈值与阶梯顺序必须由调用方（阈值夹具 + 契约）给出，契约不内置默认阈值。
观测不足时 skip 并写原因；“未触发”不等于“已验证”。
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


def _degrade_rules(contract: dict[str, Any]) -> dict[str, Any]:
    sec = require_section(contract, "degrade")
    require_keys(
        sec,
        [
            "required_thresholds",
            "ladder",
            "trigger_definitions",
            "required_step_fields",
            "required_observation_fields",
            "recovery_rule",
            "rollback_fields",
            "quality_gate_field",
            "quality_gate_required_values",
        ],
        "degrade",
    )
    ladder = sec["ladder"]
    if not isinstance(ladder, list) or not ladder or any(not isinstance(item, dict) for item in ladder):
        raise CheckError("契约 degrade.ladder 必须是非空对象列表（每步含 step 与 trigger）")
    seen: set[str] = set()
    for index, step in enumerate(ladder):
        if not isinstance(step.get("step"), str) or not step["step"]:
            raise CheckError(f"契约 degrade.ladder[{index}] 缺少 step 名称")
        if step["step"] in seen:
            raise CheckError(f"契约 degrade.ladder 步骤重复：{step['step']}")
        seen.add(step["step"])
        if not isinstance(step.get("trigger"), str) or not step["trigger"]:
            raise CheckError(f"契约 degrade.ladder[{index}] 缺少 trigger 说明")
    for key in ("required_thresholds", "required_step_fields", "required_observation_fields", "rollback_fields"):
        value = sec[key]
        if not isinstance(value, list) or not value or any(not isinstance(item, str) for item in value):
            raise CheckError(f"契约 degrade.{key} 必须是非空字符串列表")
    for key in ("quality_gate_required_values",):
        value = sec[key]
        if not isinstance(value, list) or not value or any(not isinstance(item, str) for item in value):
            raise CheckError(f"契约 degrade.{key} 必须是非空字符串列表")
    return sec


def _thresholds(rules: dict[str, Any], thresholds: dict[str, Any]) -> dict[str, float]:
    values: dict[str, float] = {}
    for name in [str(item) for item in rules["required_thresholds"]]:
        if name not in thresholds:
            raise CheckError(f"阈值夹具缺少阈值 {name}（契约不提供默认阈值）")
        value = thresholds[name]
        if not is_number(value) or value <= 0:
            raise CheckError(f"阈值夹具 {name}={value!r} 必须是正数")
        values[name] = float(value)
    return values


def _evaluate_comparisons(
    comparisons: list[dict[str, Any]],
    observation: dict[str, Any],
    thresholds: dict[str, float],
) -> tuple[bool | None, list[str]]:
    """逐条比较；任一观测缺失返回 None（skip）；全部满足才算触发。"""
    results: list[bool] = []
    reasons: list[str] = []
    for comparison in comparisons:
        metric = str(comparison["metric"])
        op = str(comparison.get("op", "gte"))
        threshold_name = str(comparison["threshold"])
        if threshold_name not in thresholds:
            raise CheckError(f"契约 degrade.trigger_definitions 引用了阈值夹具中没有的阈值：{threshold_name}")
        if metric not in observation or observation[metric] is None:
            return None, [f"观测缺少 {metric}"]
        observed = observation[metric]
        if not is_number(observed):
            raise CheckError(f"观测字段 {metric}={observed!r} 不是数字")
        bound = thresholds[threshold_name]
        if op == "gte":
            fired = observed >= bound
        elif op == "gt":
            fired = observed > bound
        elif op == "lte":
            fired = observed <= bound
        elif op == "lt":
            fired = observed < bound
        else:
            raise CheckError(f"契约 degrade trigger 含未知比较符：{op!r}")
        results.append(fired)
        reasons.append(f"{metric}={observed} {op} {threshold_name}={bound}")
    return all(results), reasons


def _validate_ladder_steps(data: dict[str, Any], rules: dict[str, Any]) -> list[dict[str, Any]]:
    ladder = rules["ladder"]
    expected_names = [str(step["step"]) for step in ladder]
    configured = data.get("ladder")
    if configured is None:
        return [{"step": name} for name in expected_names]
    if not isinstance(configured, list) or not configured:
        raise CheckError("降级夹具的 ladder 必须是非空列表")
    names: list[str] = []
    required_fields = [str(item) for item in rules["required_step_fields"]]
    for step in configured:
        if not isinstance(step, dict):
            raise CheckError("降级夹具的 ladder 每项必须是对象")
        name = step.get("step")
        if not isinstance(name, str) or not name:
            raise CheckError("降级夹具的 ladder 项缺少 step 名称")
        missing = [field for field in required_fields if field not in step or step[field] in (None, "", [])]
        if missing:
            raise CheckError(f"降级阶梯步骤 {name!r} 缺少字段：{', '.join(missing)}")
        names.append(name)
    if names != expected_names:
        raise CheckError(f"降级阶梯步骤与契约 ladder 顺序不一致：夹具 {names}，契约 {expected_names}")
    return configured


def _trigger_defs(rules: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    definitions = rules["trigger_definitions"]
    if not isinstance(definitions, dict) or not definitions:
        raise CheckError("契约 degrade.trigger_definitions 必须是非空对象")
    resolved: dict[str, list[dict[str, Any]]] = {}
    for name, definition in definitions.items():
        if not isinstance(definition, dict):
            raise CheckError(f"契约 degrade.trigger_definitions.{name} 必须是对象")
        comparisons = definition.get("comparisons")
        if not isinstance(comparisons, list) or not comparisons:
            raise CheckError(f"契约 degrade.trigger_definitions.{name}.comparisons 必须是非空列表")
        for comparison in comparisons:
            if not isinstance(comparison, dict) or "metric" not in comparison or "threshold" not in comparison:
                raise CheckError(f"契约 degrade.trigger_definitions.{name} 的比较项需含 metric/threshold/op")
        resolved[str(name)] = comparisons
    return resolved


def _recovery_rule(rules: dict[str, Any]) -> list[dict[str, Any]]:
    rule = rules["recovery_rule"]
    if not isinstance(rule, dict) or not isinstance(rule.get("all"), list) or not rule["all"]:
        raise CheckError("契约 degrade.recovery_rule 必须含非空 all 列表")
    conditions: list[dict[str, Any]] = []
    for item in rule["all"]:
        if not isinstance(item, dict) or "metric" not in item or "threshold" not in item:
            raise CheckError("契约 degrade.recovery_rule.all 每项需含 metric/threshold/op")
        conditions.append(item)
    return conditions


def run_degrade(thresholds_path: str | Path, contract: dict[str, Any]) -> dict[str, Any]:
    rules = _degrade_rules(contract)
    data = load_json(thresholds_path, "降级阈值夹具")
    checks: list[dict[str, Any]] = []

    thresholds_raw = data.get("thresholds")
    if not isinstance(thresholds_raw, dict):
        raise CheckError("降级阈值夹具缺少 thresholds 对象")
    threshold_values = _thresholds(rules, thresholds_raw)
    steps = _validate_ladder_steps(data, rules)
    trigger_defs = _trigger_defs(rules)
    conditions = _recovery_rule(rules)

    ladder = rules["ladder"]
    checks.append(check("pass", "thresholds", detail=f"{len(threshold_values)} 个阈值齐全且为正数（来自夹具，非默认）"))
    checks.append(check("pass", "ladder", detail=f"{len(steps)} 级阶梯与契约顺序一致"))

    observation = data.get("observation")
    required_obs = [str(item) for item in rules["required_observation_fields"]]
    steps_out: list[dict[str, Any]] = []
    triggered: list[str] = []

    if not isinstance(observation, dict):
        checks.append(skipped("observation", "降级夹具未提供 observation，无法判断是否触发降级"))
    else:
        missing_obs = [field for field in required_obs if field not in observation]
        if missing_obs:
            checks.append(skipped("observation", f"观测字段不全，缺少：{', '.join(missing_obs)}"))
        else:
            checks.append(check("pass", "observation", detail=f"观测字段齐全：{', '.join(required_obs)}"))
            for index, step_def in enumerate(ladder, 1):
                name = str(step_def["step"])
                trigger_name = str(step_def["trigger"])
                if trigger_name not in trigger_defs:
                    raise CheckError(f"契约 degrade.ladder 步骤 {name!r} 引用了未定义 trigger {trigger_name!r}")
                fired, reasons = _evaluate_comparisons(trigger_defs[trigger_name], observation, threshold_values)
                detail_step = next(step for step in steps if step.get("step") == name)
                entry: dict[str, Any] = {
                    "order": index,
                    "step": name,
                    "trigger": trigger_name,
                    "reason": "；".join(reasons),
                }
                if fired is None:
                    entry["status"] = "skip"
                    entry["detail"] = "观测不足，未判定"
                elif fired:
                    entry["status"] = "triggered"
                    triggered.append(name)
                    for field in [str(item) for item in rules["required_step_fields"]]:
                        if field in detail_step:
                            entry[field] = detail_step[field]
                else:
                    entry["status"] = "not_triggered"
                steps_out.append(entry)

    effective_step = triggered[-1] if triggered else None

    # 恢复条件：用 recovery_observation 按 recovery_rule 复核
    recovery_observation = data.get("recovery_observation")
    recovery_out: dict[str, Any] | None = None
    if not isinstance(recovery_observation, dict):
        checks.append(skipped("recovery", "降级夹具未提供 recovery_observation，跳过恢复条件检查"))
    else:
        missing_rec = [str(item["metric"]) for item in conditions if item["metric"] not in recovery_observation]
        if missing_rec:
            checks.append(skipped("recovery", f"recovery_observation 缺少：{', '.join(missing_rec)}"))
        else:
            not_met: list[str] = []
            details: list[str] = []
            for item in conditions:
                metric = str(item["metric"])
                threshold_name = str(item["threshold"])
                if threshold_name not in threshold_values:
                    raise CheckError(f"契约 degrade.recovery_rule 引用了阈值夹具中没有的阈值：{threshold_name}")
                op = str(item.get("op", "lte"))
                observed = recovery_observation[metric]
                if not is_number(observed):
                    raise CheckError(f"recovery_observation.{metric}={observed!r} 不是数字")
                bound = threshold_values[threshold_name]
                if op == "lte":
                    met = observed <= bound
                elif op == "lt":
                    met = observed < bound
                elif op == "gte":
                    met = observed >= bound
                elif op == "gt":
                    met = observed > bound
                else:
                    raise CheckError(f"契约 degrade recovery 含未知比较符：{op!r}")
                details.append(f"{metric}={observed} {op} {threshold_name}={bound} 为 {met}")
                if not met:
                    not_met.append(f"{metric}={observed} 未满足 {op} {threshold_name}={bound}")
            recovery_out = {
                "status": "met" if not not_met else "not_met",
                "all_met": not not_met,
                "not_met": not_met,
                "detail": "；".join(details),
            }
            checks.append(
                check(
                    "pass",
                    "recovery",
                    detail=("恢复条件已全部满足" if not not_met else f"恢复条件尚未满足：{'; '.join(not_met)}"),
                )
            )

    # 回滚条件与字段
    rollback = data.get("rollback")
    rollback_fields = [str(item) for item in rules["rollback_fields"]]
    rollback_out: dict[str, Any] | None = None
    if not isinstance(rollback, dict):
        checks.append(skipped("rollback", "降级夹具未提供 rollback 段，跳过回滚条件检查"))
    else:
        missing_rb = [field for field in rollback_fields if field not in rollback or rollback[field] in (None, "", [])]
        if missing_rb:
            checks.append(check("fail", "rollback", detail=f"回滚条件缺少字段：{', '.join(missing_rb)}"))
        else:
            rollback_out = {field: rollback[field] for field in rollback_fields}
            checks.append(check("pass", "rollback", detail="回滚字段齐全"))

    # 质量门：切小模型/量化版本上线前必须标 required 并指向评测协议与回归门
    quant_step_present = any(str(step["step"]) in {"smaller_or_quantized_model", "quantized_model"} for step in ladder)
    quality_gate_field = str(rules["quality_gate_field"])
    quality_values = [str(item) for item in rules["quality_gate_required_values"]]
    gate_out: dict[str, Any] | None = None
    if not quant_step_present:
        checks.append(skipped("quality_gate", "契约 ladder 未包含切小模型/量化步骤，跳过质量门检查"))
    else:
        version_info = data.get(quality_gate_field)
        if not isinstance(version_info, dict):
            checks.append(
                check(
                    "fail",
                    "quality_gate",
                    detail=(
                        f"降级夹具缺少 {quality_gate_field} 对象：量化/切小模型版本上线前必须声明 "
                        f"quality_gate={'/'.join(quality_values)} 并附 evaluation_evidence"
                    ),
                )
            )
        else:
            gate_value = version_info.get("quality_gate")
            evidence = version_info.get("evaluation_evidence")
            if gate_value in quality_values and isinstance(evidence, str) and evidence.strip():
                gate_out = {
                    "version_ref": version_info.get("version_ref"),
                    "quality_gate": gate_value,
                    "evaluation_evidence": evidence,
                }
                checks.append(
                    check(
                        "pass",
                        "quality_gate",
                        detail=f"量化/切小模型版本 quality_gate={gate_value}，评测依据：{evidence}",
                    )
                )
            else:
                checks.append(
                    check(
                        "fail",
                        "quality_gate",
                        detail=(
                            f"量化/切小模型版本 quality_gate={gate_value!r}（应为 {'/'.join(quality_values)}），"
                            "且必须附 evaluation_evidence（指向评测协议与回归门）"
                        ),
                    )
                )

    result = report("degrade", thresholds_path, checks)
    result.update(
        {
            "effective_step": effective_step,
            "triggered_steps": triggered,
            "steps": steps_out,
            "recovery_checks": recovery_out,
            "rollback": rollback_out,
            "quality_gate": gate_out,
            "thresholds": threshold_values,
            "not_triggered_is_not_verified": True,
            "note_boundary": "夹具未触发降级只说明观测未过阈值，不代表容量/降级方案已验证；未跑过载演练前不得写“已验证”",
        }
    )
    return result
