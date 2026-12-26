"""b10 指标目录：口径校验、指标树与护栏绑定（教学最小实现）。

合成夹具，不是数据集；不用于业务读数、不进入案例圣经。
指标树是通用教学抽象结构（“成交额类 = 流量 × 转化率 × 客单价”），不绑定任何平台事实。
"""

from __future__ import annotations

from typing import Any, Iterable

import data
from data import Fixture, denominator_field

REQUIRED_FIELDS = (
    "metric_id",
    "key",
    "name",
    "kind",
    "unit",
    "numerator",
    "window_days",
    "dedup_rule",
    "attribution_window_days",
    "source",
    "version",
    "owner",
)
RATE_KEYS = {"conversion_rate", "complaint_rate"}
SUM_KEYS = {"traffic", "gmv_like"}
ALLOWED_DEDUP = {"user", "user_day", "order", "session"}
GUARDRAIL_KEY = "complaint_rate"
GUARDRAIL_MAX_RATE = 0.03  # 教学阈值，不是平台护栏规则或阈值

# 教学抽象指标树：父指标 = 子指标（乘法）。
METRIC_TREE = {
    "root": "gmv_like",
    "relation": "product",
    "children": ["traffic", "conversion_rate", "aov"],
}


def validate_definition(definition: dict[str, Any]) -> list[str]:
    """校验单条口径定义；返回问题列表，空列表表示通过。"""
    issues: list[str] = []
    for field in REQUIRED_FIELDS:
        value = definition.get(field)
        if value is None or value == "":
            issues.append(f"missing:{field}")
    kind = definition.get("kind")
    key = definition.get("key")
    if kind == "rate":
        if not definition.get("denominator"):
            issues.append("rate_requires_denominator")
        if definition.get("unit") != "ratio":
            issues.append("rate_unit_must_be_ratio")
    if kind == "ratio":
        if not definition.get("denominator"):
            issues.append("ratio_requires_denominator")
    if not isinstance(definition.get("window_days"), int) or definition.get("window_days", 0) < 1:
        issues.append("window_days_invalid")
    attr = definition.get("attribution_window_days")
    if not isinstance(attr, int) or attr < 0:
        issues.append("attribution_window_invalid")
    if definition.get("dedup_rule") not in ALLOWED_DEDUP:
        issues.append("dedup_rule_invalid")
    if key in RATE_KEYS and kind != "rate":
        issues.append("rate_key_kind_mismatch")
    if key in SUM_KEYS and kind not in ("sum",):
        issues.append("sum_key_kind_mismatch")
    return issues


def validate_catalog(fixture: Fixture) -> dict[str, Any]:
    """校验整份指标目录：口径字段合法 + (key, version) 唯一 + ID 前缀合规。"""
    issues: dict[str, list[str]] = {}
    seen: set[tuple[str, str]] = set()
    for definition in fixture.definitions:
        metric_id = str(definition.get("metric_id", ""))
        problems = validate_definition(definition)
        key_version = (str(definition.get("key", "")), str(definition.get("version", "")))
        if key_version in seen:
            problems.append("duplicate_key_version")
        seen.add(key_version)
        if problems:
            issues[metric_id] = problems
    ids = [str(item.get("metric_id", "")) for item in fixture.definitions]
    tokens = {data.leading_token(value) for value in ids}
    prefix_ok = tokens == {"XM"} and not (tokens & set(data.REGISTERED_PREFIXES))
    return {
        "ok": not issues and prefix_ok and len(ids) == len(set(ids)),
        "checked": len(fixture.definitions),
        "issues": issues,
        "prefix_ok": prefix_ok,
    }


def lookup(fixture: Fixture, key: str, version: str = "v1") -> dict[str, Any]:
    """按 key + version 取口径定义；找不到时报 ValueError。"""
    for definition in fixture.definitions:
        if definition["key"] == key and definition["version"] == version:
            return definition
    raise ValueError(f"未找到口径：key={key} version={version}")


def _sum_rows(rows: Iterable[dict[str, Any]], field: str) -> int:
    return int(sum(int(row[field]) for row in rows))


def tree_check(fixture: Fixture, version: str = "v1", days: range | None = None) -> dict[str, Any]:
    """在一致口径的干净窗口上校验乘法树：成交额类 = 流量 × 转化率 × 客单价。"""
    day_list = list(days) if days is not None else list(range(1, 8))
    rows = [
        row
        for row in fixture.daily
        if row["day"] in day_list and row["definition_version"] == version and row["quality_flag"] is None
    ]
    traffic = _sum_rows(rows, denominator_field(version))
    orders = _sum_rows(rows, "orders")
    amount = _sum_rows(rows, "amount")
    conversion_rate = orders / traffic if traffic else 0.0
    aov = amount / orders if orders else 0.0
    product = traffic * conversion_rate * aov
    tolerance = max(1.0, 0.01 * amount)
    return {
        "note": "指标树为通用教学抽象结构；拆解是描述性拆解，不是因果",
        "version": version,
        "days": day_list,
        "factors": {
            "traffic": float(traffic),
            "conversion_rate": conversion_rate,
            "aov": aov,
        },
        "reported_gmv": float(amount),
        "product_of_factors": float(product),
        "consistent": abs(product - amount) <= tolerance,
        "tolerance": tolerance,
    }


def guardrail_binding(fixture: Fixture) -> dict[str, Any]:
    """护栏绑定：把投诉率挂到“订单”节点上，并用教学阈值检查是否越线。"""
    definition = lookup(fixture, GUARDRAIL_KEY, "v1")
    rows = [row for row in fixture.daily if row["quality_flag"] is None]
    orders = _sum_rows(rows, "orders")
    complaints = _sum_rows(rows, "complaints")
    rate = complaints / orders if orders else 0.0
    return {
        "metric_id": definition["metric_id"],
        "key": GUARDRAIL_KEY,
        "bound_to": "orders",
        "rate": rate,
        "teaching_threshold": GUARDRAIL_MAX_RATE,
        "over_threshold": rate > GUARDRAIL_MAX_RATE,
        "note": "教学抽象定义与阈值，不是平台护栏规则或阈值",
    }


__all__ = [
    "ALLOWED_DEDUP",
    "GUARDRAIL_KEY",
    "GUARDRAIL_MAX_RATE",
    "METRIC_TREE",
    "REQUIRED_FIELDS",
    "guardrail_binding",
    "lookup",
    "tree_check",
    "validate_catalog",
    "validate_definition",
]
