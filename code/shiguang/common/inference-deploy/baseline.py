"""性能基线汇总：校验列与状态，计算成功率、超时率、TTFT/TPOT/端到端分位。

基线夹具只是测试夹具，不是数据集；这里只做软件统计，不衡量模型质量，也不是实测结论。
TPOT 定义：(total_s - ttft_s) / (output_tokens - 1)；output_tokens <= 1 的边界行无法按公式校验。
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

from common import (
    FIXTURE_NOTICE,
    CheckError,
    check,
    is_number,
    load_csv_rows,
    report,
    require_keys,
    require_section,
    skipped,
)

SUPPORTED_PERCENTILE_METHODS = {"nearest_rank"}


def nearest_rank(values: list[float], percentile: float) -> float | None:
    """最近秩法分位：rank = ceil(p/100 * n)，取排序后的第 rank 个值。"""
    if not values:
        return None
    ordered = sorted(values)
    rank = math.ceil(percentile / 100 * len(ordered))
    rank = max(1, min(rank, len(ordered)))
    return ordered[rank - 1]


def _baseline_rules(contract: dict[str, Any]) -> dict[str, Any]:
    sec = require_section(contract, "baseline")
    require_keys(
        sec,
        [
            "required_fields",
            "allowed_status",
            "percentiles",
            "percentile_method",
            "min_samples",
            "max_timeout_rate",
        ],
        "baseline",
    )
    if sec["percentile_method"] not in SUPPORTED_PERCENTILE_METHODS:
        raise CheckError(
            f"契约 baseline.percentile_method 不支持：{sec['percentile_method']!r}；"
            f"可选：{', '.join(sorted(SUPPORTED_PERCENTILE_METHODS))}"
        )
    percentile_values = sec["percentiles"]
    if not isinstance(percentile_values, list) or not percentile_values:
        raise CheckError("契约 baseline.percentiles 必须是非空列表")
    for item in percentile_values:
        if not is_number(item) or not 0 < float(item) <= 100:
            raise CheckError(f"契约 baseline.percentiles 含非法分位：{item!r}")
    if not isinstance(sec["min_samples"], int) or isinstance(sec["min_samples"], bool) or sec["min_samples"] < 1:
        raise CheckError("契约 baseline.min_samples 必须是 >= 1 的整数")
    max_timeout = sec["max_timeout_rate"]
    if not is_number(max_timeout) or not 0 <= float(max_timeout) <= 1:
        raise CheckError("契约 baseline.max_timeout_rate 必须在 [0, 1]")
    allowed_status = sec["allowed_status"]
    if (
        not isinstance(allowed_status, list)
        or not allowed_status
        or any(not isinstance(item, str) or not item for item in allowed_status)
    ):
        raise CheckError("契约 baseline.allowed_status 必须是非空字符串列表")
    required_fields = sec["required_fields"]
    if (
        not isinstance(required_fields, list)
        or not required_fields
        or any(not isinstance(item, str) or not item for item in required_fields)
    ):
        raise CheckError("契约 baseline.required_fields 必须是非空字符串列表")
    return sec


def _percentile_label(percentile: float) -> str:
    whole = int(percentile)
    return f"p{whole}" if float(percentile) == whole else f"p{percentile}"


def _round(value: float, digits: int = 4) -> float:
    return round(float(value), digits)


def run_baseline(csv_path: str | Path, contract: dict[str, Any]) -> dict[str, Any]:
    rules = _baseline_rules(contract)
    rows, fieldnames = load_csv_rows(csv_path, "基线 CSV")
    checks: list[dict[str, Any]] = []

    required_fields = [str(item) for item in rules["required_fields"]]
    missing_columns = [field for field in required_fields if field not in fieldnames]
    if missing_columns:
        checks.append(check("fail", "required_fields", detail=f"基线 CSV 缺少列：{', '.join(missing_columns)}"))
    else:
        checks.append(check("pass", "required_fields", detail=f"{len(required_fields)} 个必填列齐全"))

    allowed_status = [str(item) for item in rules["allowed_status"]]
    status_invalid: list[str] = []
    if "status" in fieldnames:
        for index, row in enumerate(rows, 1):
            status = (row.get("status") or "").strip()
            if status not in allowed_status:
                request_id = row.get("request_id") or f"row-{index}"
                status_invalid.append(f"{request_id}={status!r}")
        if status_invalid:
            checks.append(check("fail", "allowed_status", detail=f"非法状态值：{'; '.join(status_invalid[:5])}"))
        else:
            checks.append(check("pass", "allowed_status", detail=f"状态值均在 {allowed_status} 内"))
    else:
        checks.append(skipped("allowed_status", "缺少 status 列，无法校验状态值"))

    if missing_columns or status_invalid:
        checks.extend(
            [
                skipped("numeric_fields", "列或状态校验未通过，未解析数值"),
                skipped("timeout_rate", "列或状态校验未通过，未计算超时率"),
                skipped("tpot_formula", "列或状态校验未通过，未校验 TPOT 公式"),
                skipped("percentiles", "列或状态校验未通过，未计算分位"),
            ]
        )
        result = report("baseline", csv_path, checks)
        result.update({"n": len(rows), "percentiles": None, "means": None, "note": FIXTURE_NOTICE})
        return result

    numeric_errors: list[str] = []
    parsed: list[tuple[str, dict[str, float]]] = []
    numeric_fields = ["ttft_s", "tpot_s", "total_s", "output_tokens"]
    for index, row in enumerate(rows, 1):
        if (row.get("status") or "").strip() != "ok":
            continue
        request_id = row.get("request_id") or f"row-{index}"
        values: dict[str, float] = {}
        for field in numeric_fields:
            raw = (row.get(field) or "").strip()
            try:
                value = float(raw)
            except ValueError:
                numeric_errors.append(f"{request_id}.{field}={raw!r} 不是数字")
                continue
            if math.isnan(value) or math.isinf(value):
                numeric_errors.append(f"{request_id}.{field} 不是有限数")
                continue
            values[field] = value
        if len(values) != len(numeric_fields):
            continue
        if any(values[field] < 0 for field in ("ttft_s", "tpot_s", "total_s")):
            numeric_errors.append(f"{request_id} 存在负的延迟值")
            continue
        if values["output_tokens"] <= 0 or values["output_tokens"] != int(values["output_tokens"]):
            numeric_errors.append(f"{request_id}.output_tokens={values['output_tokens']!r} 必须是正整数")
            continue
        parsed.append((request_id, values))

    if numeric_errors:
        checks.append(check("fail", "numeric_fields", detail="；".join(numeric_errors[:5])))
        checks.extend(
            [
                skipped("timeout_rate", "数值校验未通过，未计算超时率"),
                skipped("tpot_formula", "数值校验未通过，未校验 TPOT 公式"),
                skipped("percentiles", "数值校验未通过，未计算分位"),
            ]
        )
        result = report("baseline", csv_path, checks)
        result.update({"n": len(rows), "percentiles": None, "means": None, "note": FIXTURE_NOTICE})
        return result
    checks.append(check("pass", "numeric_fields", detail=f"{len(parsed)} 条 status=ok 样本数值合法"))

    n = len(rows)
    counts: dict[str, int] = {}
    for status in allowed_status:
        counts[status] = sum(1 for row in rows if (row.get("status") or "").strip() == status)
    success_rate = counts.get("ok", 0) / n if n else 0.0
    timeout_rate = counts.get("timeout", 0) / n if n else 0.0

    max_timeout_rate = float(rules["max_timeout_rate"])
    if timeout_rate > max_timeout_rate:
        checks.append(
            check(
                "fail",
                "timeout_rate",
                detail=f"timeout_rate={timeout_rate:.4f} > max_timeout_rate={max_timeout_rate}",
            )
        )
    else:
        checks.append(
            check(
                "pass",
                "timeout_rate",
                detail=f"timeout_rate={timeout_rate:.4f} <= max_timeout_rate={max_timeout_rate}",
            )
        )

    min_samples = int(rules["min_samples"])
    if n < min_samples:
        checks.extend(
            [
                skipped("min_samples", f"样本数 {n} < min_samples {min_samples}"),
                skipped("tpot_formula", "样本不足，未校验 TPOT 公式"),
                skipped("percentiles", "样本不足，未计算分位"),
            ]
        )
        result = report("baseline", csv_path, checks)
        result.update(
            {
                "n": n,
                "counts": counts,
                "success_rate": _round(success_rate),
                "timeout_rate": _round(timeout_rate),
                "max_timeout_rate": max_timeout_rate,
                "percentiles": None,
                "means": None,
                "note": FIXTURE_NOTICE,
            }
        )
        return result

    checks.append(check("pass", "min_samples", detail=f"样本数 {n} >= min_samples {min_samples}"))

    boundaries = [request_id for request_id, values in parsed if values["output_tokens"] <= 1]
    candidates = [(request_id, values) for request_id, values in parsed if values["output_tokens"] > 1]
    if not candidates:
        checks.append(
            skipped(
                "tpot_formula",
                "没有 output_tokens > 1 的成功样本，无法按 (total_s - ttft_s)/(output_tokens - 1) 校验 TPOT",
            )
        )
    else:
        mismatches: list[str] = []
        for request_id, values in candidates:
            expected = (values["total_s"] - values["ttft_s"]) / (values["output_tokens"] - 1)
            if not math.isclose(values["tpot_s"], expected, rel_tol=1e-6, abs_tol=1e-9):
                mismatches.append(f"{request_id}: tpot_s={values['tpot_s']} != 公式值 {expected:.6f}")
        if mismatches:
            checks.append(check("fail", "tpot_formula", detail="；".join(mismatches[:5])))
        else:
            detail = f"{len(candidates)} 条样本的 tpot_s 与 (total_s - ttft_s)/(output_tokens - 1) 一致"
            if boundaries:
                detail += f"；{len(boundaries)} 条 output_tokens<=1 的边界行跳过公式校验"
            checks.append(check("pass", "tpot_formula", detail=detail))

    if not parsed:
        checks.append(skipped("percentiles", "没有 status=ok 的样本，无法计算延迟分位"))
        percentiles_out: dict[str, dict[str, float]] | None = None
        means_out: dict[str, float] | None = None
    else:
        percentiles_out = {}
        means_out = {}
        for field in ("ttft_s", "tpot_s", "total_s"):
            values = [values[field] for _, values in parsed]
            percentiles_out[field] = {
                _percentile_label(float(p)): _round(nearest_rank(values, float(p)) or 0.0) for p in rules["percentiles"]
            }
            means_out[field] = _round(sum(values) / len(values))
        labels = ", ".join(_percentile_label(float(p)) for p in rules["percentiles"])
        checks.append(
            check(
                "pass",
                "percentiles",
                detail=f"对 {len(parsed)} 条 status=ok 样本按 {rules['percentile_method']} 计算 {labels}",
            )
        )

    result = report("baseline", csv_path, checks)
    result.update(
        {
            "n": n,
            "counts": counts,
            "success_rate": _round(success_rate),
            "timeout_rate": _round(timeout_rate),
            "max_timeout_rate": max_timeout_rate,
            "percentile_method": rules["percentile_method"],
            "percentiles": percentiles_out,
            "means": means_out,
            "note": FIXTURE_NOTICE,
        }
    )
    return result
