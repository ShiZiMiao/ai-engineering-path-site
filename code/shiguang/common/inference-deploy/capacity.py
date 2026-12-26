"""容量与余量估算：目标 RPS、余量比例、输出长度、单实例吞吐 → 实例数与余量。

全部参数来自场景夹具并标“示例参数，不是报价、不是实测”；余量必须由调用方显式给出且 > 0。
"""

from __future__ import annotations

import math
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

SUPPORTED_ROUNDING = {"ceil"}


def _capacity_rules(contract: dict[str, Any]) -> dict[str, Any]:
    sec = require_section(contract, "capacity")
    require_keys(
        sec,
        ["required_scenario_fields", "usage_rules", "optional_scenario_fields", "rounding"],
        "capacity",
    )
    if sec["rounding"] not in SUPPORTED_ROUNDING:
        raise CheckError(f"契约 capacity.rounding 不支持：{sec['rounding']!r}")
    required = sec["required_scenario_fields"]
    if not isinstance(required, list) or not required or any(not isinstance(item, str) for item in required):
        raise CheckError("契约 capacity.required_scenario_fields 必须是非空字符串列表")
    usage_rules = sec["usage_rules"]
    if not isinstance(usage_rules, dict) or not usage_rules:
        raise CheckError("契约 capacity.usage_rules 必须是非空对象")
    optional = sec["optional_scenario_fields"]
    if not isinstance(optional, list) or any(not isinstance(item, str) for item in optional):
        raise CheckError("契约 capacity.optional_scenario_fields 必须是字符串列表")
    return sec


def _check_range(name: str, value: Any, rule: Any) -> str | None:
    if not is_number(value):
        return f"{name}={value!r} 不是数字"
    if not isinstance(rule, dict) or not rule:
        raise CheckError(f"契约 capacity.usage_rules.{name} 必须是非空对象")
    for op, bound in rule.items():
        if not is_number(bound):
            raise CheckError(f"契约 capacity.usage_rules.{name}.{op} 不是数字")
        if op == "gt" and not value > bound:
            return f"{name}={value} 必须 > {bound}"
        if op == "gte" and not value >= bound:
            return f"{name}={value} 必须 >= {bound}"
        if op == "lt" and not value < bound:
            return f"{name}={value} 必须 < {bound}"
        if op == "lte" and not value <= bound:
            return f"{name}={value} 必须 <= {bound}"
        if op not in {"gt", "gte", "lt", "lte"}:
            raise CheckError(f"契约 capacity.usage_rules.{name} 含未知比较符：{op!r}")
    return None


def _round(value: float, digits: int = 4) -> float:
    return round(float(value), digits)


def run_capacity(scenario_path: str | Path, contract: dict[str, Any]) -> dict[str, Any]:
    rules = _capacity_rules(contract)
    scenario = load_json(scenario_path, "容量场景")
    checks: list[dict[str, Any]] = []

    required = [str(item) for item in rules["required_scenario_fields"]]
    missing = [name for name in required if name not in scenario or scenario[name] is None]
    if missing:
        raise CheckError(f"容量场景缺少必需字段：{', '.join(missing)}")

    usage_rules = rules["usage_rules"]
    problems: list[str] = []
    for name, rule in usage_rules.items():
        if name not in scenario:
            raise CheckError(f"契约 capacity.usage_rules 引用了场景中不存在的字段：{name}")
        problem = _check_range(name, scenario[name], rule)
        if problem:
            problems.append(problem)
    if problems:
        raise CheckError("容量场景超出范围：" + "；".join(problems))
    checks.append(check("pass", "required_fields", detail=f"{len(required)} 个必填场景字段齐全"))
    checks.append(check("pass", "usage_rules", detail="余量与各需求参数均 > 0（不设默认余量）"))

    target_rps = float(scenario["target_rps"])
    headroom_ratio = float(scenario["headroom_ratio"])
    max_concurrency = float(scenario["max_concurrency"])
    avg_output = float(scenario["avg_output_tokens"])
    p95_output = float(scenario["p95_output_tokens"])
    tps = float(scenario["tokens_per_second"])

    if p95_output < avg_output:
        checks.append(
            check(
                "fail",
                "output_tokens_consistent",
                detail=f"p95_output_tokens={p95_output} < avg_output_tokens={avg_output}，场景参数矛盾",
            )
        )
    else:
        checks.append(
            check(
                "pass",
                "output_tokens_consistent",
                detail=f"avg_output_tokens={avg_output:g}, p95_output_tokens={p95_output:g}（分别用于常态与尾部容量）",
            )
        )

    base_demand = target_rps * avg_output
    peak_demand = base_demand * (1.0 + headroom_ratio)
    required_instances = math.ceil(peak_demand / tps)
    aggregate_capacity = required_instances * tps
    reserved_capacity = aggregate_capacity - base_demand
    reserved_ratio = reserved_capacity / base_demand
    used_ratio = base_demand / aggregate_capacity

    p95_demand = target_rps * p95_output
    p95_peak_demand = p95_demand * (1.0 + headroom_ratio)
    p95_instances = math.ceil(p95_peak_demand / tps)

    checks.append(
        check(
            "pass",
            "instances",
            detail=(
                f"常态需求 {base_demand:g} token/s × (1+{headroom_ratio:g}) = {peak_demand:g} token/s；"
                f"{math.ceil(peak_demand / tps)} 个实例（单实例 {tps:g} token/s，向上取整）"
            ),
        )
    )
    checks.append(
        check(
            "pass",
            "headroom",
            detail=(
                f"预留 {reserved_capacity:g} token/s（{reserved_ratio:.4f} 倍常态需求）；"
                f"常态下实例聚合能力利用率 {used_ratio:.4f}；按输出 P95 需 {p95_instances} 个实例（p95_instances）"
            ),
        )
    )

    avg_latency = scenario.get("avg_latency_s")
    concurrency_usage: dict[str, Any]
    if avg_latency is None:
        checks.append(skipped("concurrency", "场景未提供可选字段 avg_latency_s，无法估算在途并发"))
        concurrency_usage = {"status": "skip", "reason": "未提供 avg_latency_s"}
    elif not is_number(avg_latency) or avg_latency <= 0:
        checks.append(check("fail", "concurrency", detail=f"avg_latency_s={avg_latency!r} 必须是正数"))
        concurrency_usage = {"status": "fail", "reason": "avg_latency_s 非法"}
    else:
        required_inflight = math.ceil(target_rps * float(avg_latency))
        aggregate_concurrency = int(max_concurrency) * required_instances
        within_cap = required_inflight <= aggregate_concurrency
        concurrency_usage = {
            "status": "pass" if within_cap else "fail",
            "required_inflight_example": required_inflight,
            "max_concurrency_per_instance": int(max_concurrency),
            "aggregate_concurrency_cap": aggregate_concurrency,
            "usage_ratio": _round(required_inflight / aggregate_concurrency),
        }
        if within_cap:
            checks.append(
                check(
                    "pass",
                    "concurrency",
                    detail=(
                        f"在途并发估算 ceil({target_rps:g}×{avg_latency:g})={required_inflight}；"
                        f"并发上限 {int(max_concurrency)}×{required_instances} 实例={aggregate_concurrency}"
                    ),
                )
            )
        else:
            checks.append(
                check(
                    "fail",
                    "concurrency",
                    detail=(
                        f"在途并发估算 {required_inflight} 超过聚合并发上限 {aggregate_concurrency}"
                        f"（{int(max_concurrency)}×{required_instances}）；需提高并发上限或增加实例"
                    ),
                )
            )

    assumptions = [
        f"单实例有效吞吐 tokens_per_second={tps:g}（示例参数，非实测）",
        f"余量比例 headroom_ratio={headroom_ratio:g}（调用方给出，不设默认值）",
        f"常态需求 = target_rps × avg_output_tokens = {target_rps:g}×{avg_output:g}",
        f"尾部需求 = target_rps × p95_output_tokens = {target_rps:g}×{p95_output:g}",
        "输出长度分布按 avg 与 p95 两档粗算；未建模排队、重试与缓存",
        EXAMPLE_PARAM_NOTICE,
    ]

    result = report("capacity", scenario_path, checks)
    result.update(
        {
            "required_instances": required_instances,
            "p95_required_instances": p95_instances,
            "headroom": {
                "ratio": headroom_ratio,
                "base_demand_tokens_per_second": _round(base_demand),
                "peak_demand_tokens_per_second": _round(peak_demand),
                "aggregate_capacity_tokens_per_second": _round(aggregate_capacity),
                "reserved_tokens_per_second": _round(reserved_capacity),
                "reserved_ratio": _round(reserved_ratio),
                "used_ratio": _round(used_ratio),
            },
            "max_concurrency_usage": concurrency_usage,
            "assumptions": assumptions,
            "example_notice": EXAMPLE_PARAM_NOTICE,
            "note": FIXTURE_NOTICE,
        }
    )
    return result
