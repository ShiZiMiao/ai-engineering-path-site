"""推理成本估算：按示例参数把 GPU 机时、利用率与吞吐换算成每百万 token 成本。

所有参数来自调用方传入的参数夹具（标“示例参数，不是报价、不是实测”），不内置价格或默认阈值。
公式：每单位 token 成本 = 实例数 × 每实例 GPU 数 × 每小时每 GPU 示例成本 × 小时数
                       ÷ (实例数 × 吞吐 token/s × 利用率 × 小时数 × 3600) × 单位 token 数。
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from common import (
    EXAMPLE_PARAM_NOTICE,
    FIXTURE_NOTICE,
    CheckError,
    check,
    is_number,
    load_json,
    report,
    require_keys,
    require_section,
    skipped,
)


def _cost_rules(contract: dict[str, Any]) -> dict[str, Any]:
    sec = require_section(contract, "cost")
    require_keys(
        sec,
        ["required_params", "unit_label", "range_rules", "sensitivity_fields"],
        "cost",
    )
    required = sec["required_params"]
    if not isinstance(required, list) or not required or any(not isinstance(item, str) for item in required):
        raise CheckError("契约 cost.required_params 必须是非空字符串列表")
    range_rules = sec["range_rules"]
    if not isinstance(range_rules, dict) or not range_rules:
        raise CheckError("契约 cost.range_rules 必须是非空对象")
    sensitivity_fields = sec["sensitivity_fields"]
    if not isinstance(sensitivity_fields, list) or any(not isinstance(item, str) for item in sensitivity_fields):
        raise CheckError("契约 cost.sensitivity_fields 必须是字符串列表")
    return sec


def _validate_range(name: str, value: Any, rule: Any) -> str | None:
    if not is_number(value):
        return f"{name} 不是数字：{value!r}"
    if not isinstance(rule, dict) or not rule:
        raise CheckError(f"契约 cost.range_rules.{name} 必须是非空对象")
    for op, bound in rule.items():
        if not is_number(bound):
            raise CheckError(f"契约 cost.range_rules.{name}.{op} 不是数字")
        if op == "gt" and not value > bound:
            return f"{name}={value} 必须 > {bound}"
        if op == "gte" and not value >= bound:
            return f"{name}={value} 必须 >= {bound}"
        if op == "lt" and not value < bound:
            return f"{name}={value} 必须 < {bound}"
        if op == "lte" and not value <= bound:
            return f"{name}={value} 必须 <= {bound}"
        if op not in {"gt", "gte", "lt", "lte"}:
            raise CheckError(f"契约 cost.range_rules.{name} 含未知比较符：{op!r}")
    return None


def _round(value: float, digits: int = 6) -> float:
    return round(float(value), digits)


def _cost_per_unit(params: dict[str, Any], utilization: float, tokens_per_second: float) -> float:
    instances = float(params["instances"])
    total_tokens = instances * tokens_per_second * utilization * float(params["hours"]) * 3600.0
    total_cost = (
        instances
        * float(params["gpu_per_instance"])
        * float(params["hourly_cost_per_gpu_example"])
        * float(params["hours"])
    )
    return total_cost / total_tokens * float(params["units"])


def run_cost(params_path: str | Path, contract: dict[str, Any]) -> dict[str, Any]:
    rules = _cost_rules(contract)
    data = load_json(params_path, "成本参数")
    checks: list[dict[str, Any]] = []

    required_params = [str(item) for item in rules["required_params"]]
    missing = [name for name in required_params if name not in data or data[name] is None]
    if missing:
        raise CheckError(f"成本参数缺少必需字段：{', '.join(missing)}")

    range_rules = rules["range_rules"]
    problems: list[str] = []
    for name, rule in range_rules.items():
        if name not in data:
            raise CheckError(f"契约 cost.range_rules 引用了参数夹具中不存在的字段：{name}")
        problem = _validate_range(name, data[name], rule)
        if problem:
            problems.append(problem)
    if problems:
        raise CheckError("成本参数超出范围：" + "；".join(problems))

    checks.append(check("pass", "required_params", detail=f"{len(required_params)} 个必需参数齐全"))
    checks.append(check("pass", "range_rules", detail="参数均满足契约范围（正数、利用率 ∈ (0,1] 等）"))

    hourly = float(data["hourly_cost_per_gpu_example"])
    gpus = float(data["gpu_per_instance"])
    instances = float(data["instances"])
    utilization = float(data["utilization"])
    tps = float(data["tokens_per_second"])
    hours = float(data["hours"])

    total_gpu_hours = instances * gpus * hours
    total_cost = total_gpu_hours * hourly
    total_tokens = instances * tps * utilization * hours * 3600.0
    cost_per_unit = _cost_per_unit(data, utilization, tps)
    unit_label = str(rules["unit_label"])

    checks.append(
        check(
            "pass",
            "cost_computed",
            detail=(
                f"机时 {total_gpu_hours:g} GPU-hour × {hourly:g} = {total_cost:g}；"
                f"有效 token {total_tokens:,.0f}；{unit_label}={cost_per_unit:.6f}"
            ),
        )
    )

    sensitivity_fields = [str(item) for item in rules["sensitivity_fields"]]
    sensitivity_block = data.get("sensitivity")
    sensitivity: list[dict[str, Any]] | None = None
    if sensitivity_block is None:
        checks.append(skipped("sensitivity", "参数夹具未提供 sensitivity 段，跳过敏感性对照"))
    elif not isinstance(sensitivity_block, dict):
        checks.append(check("fail", "sensitivity", detail="sensitivity 不是对象"))
    else:
        missing_sens = [name for name in sensitivity_fields if name not in sensitivity_block]
        if missing_sens:
            checks.append(check("fail", "sensitivity", detail=f"sensitivity 缺少字段：{', '.join(missing_sens)}"))
        else:
            utilization_delta = sensitivity_block["utilization_delta"]
            throughput_ratio = sensitivity_block["throughput_delta_ratio"]
            if not is_number(utilization_delta) or not is_number(throughput_ratio):
                raise CheckError("sensitivity 字段必须是数字")
            sensitivity = []
            for label, new_util, new_tps in (
                ("utilization_down", utilization - float(utilization_delta), tps),
                ("utilization_up", utilization + float(utilization_delta), tps),
                ("throughput_down", utilization, tps * (1.0 - float(throughput_ratio))),
                ("throughput_up", utilization, tps * (1.0 + float(throughput_ratio))),
            ):
                if not 0 < new_util <= 1 or new_tps <= 0:
                    sensitivity.append(
                        {
                            "variant": label,
                            "status": "skip",
                            "reason": f"变动后参数越界：utilization={new_util:.4f}, tokens_per_second={new_tps:.4f}",
                        }
                    )
                    continue
                variant_cost = _cost_per_unit(data, new_util, new_tps)
                sensitivity.append(
                    {
                        "variant": label,
                        "utilization": _round(new_util, 4),
                        "tokens_per_second": _round(new_tps, 4),
                        "cost_per_unit": _round(variant_cost),
                        "delta_vs_base": _round(variant_cost - cost_per_unit),
                    }
                )
            skipped_variants = [item["variant"] for item in sensitivity if item.get("status") == "skip"]
            if skipped_variants:
                checks.append(
                    skipped(
                        "sensitivity_variant",
                        f"变动后参数越界，未计算的变体：{', '.join(skipped_variants)}",
                    )
                )
            else:
                checks.append(
                    check(
                        "pass",
                        "sensitivity",
                        detail=f"利用率 {utilization}±{utilization_delta}、吞吐 ±{throughput_ratio} 的对照已计算",
                    )
                )

    input_terms = [
        {
            "name": name,
            "value": data[name],
            "source": f"params.{name}",
        }
        for name in required_params
    ]

    result = report("cost", params_path, checks)
    result.update(
        {
            "unit_label": unit_label,
            "cost_per_unit": _round(cost_per_unit),
            "total_cost_example": _round(total_cost),
            "total_tokens": _round(total_tokens, 2),
            "input_terms": input_terms,
            "sensitivity": sensitivity,
            "example_notice": EXAMPLE_PARAM_NOTICE,
            "note": FIXTURE_NOTICE,
        }
    )
    if sensitivity is not None and any(item.get("status") == "skip" for item in sensitivity):
        result["sensitivity_skipped"] = [item["variant"] for item in sensitivity if item.get("status") == "skip"]
    return result
