"""metrics：指标样本按服务/指标/窗口聚合，输出计数、成功率、错误率、超时率、分位与窗口缺口。

窗口、分位、分位方法与指标角色（请求/成功/错误/超时/延迟）全部由夹具的
`# params: {...}` 头或调用方显式参数给出；契约不内置默认阈值/窗口/分位/seed。
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from common import (
    CheckError,
    check,
    is_number,
    load_csv_with_params,
    load_params_override,
    parse_utc,
    percentile_nearest_rank,
    report,
    require_keys,
    require_section,
    skipped,
)

REQUIRED_CONTRACT_KEYS = [
    "required_columns",
    "optional_columns",
    "metric_roles",
    "allowed_metric_names",
    "percentile_method",
    "params_required",
]
REQUIRED_PARAM_KEYS = ["window_seconds", "percentiles", "bucket_origin"]
ALLOWED_METHODS = {"nearest_rank"}


def _validate_contract(contract: dict[str, Any]) -> dict[str, Any]:
    section = require_section(contract, "metrics")
    require_keys(section, REQUIRED_CONTRACT_KEYS, "metrics")
    if section["percentile_method"] not in ALLOWED_METHODS:
        raise CheckError(f"契约 metrics.percentile_method 仅支持 nearest_rank：{section['percentile_method']!r}")
    if not isinstance(section["required_columns"], list) or not section["required_columns"]:
        raise CheckError("契约 metrics.required_columns 必须是非空列表")
    roles = section["metric_roles"]
    if not isinstance(roles, dict) or not isinstance(roles.get("metric_name"), str):
        raise CheckError("契约 metrics.metric_roles 必须含 metric_name")
    return section


def _validate_params(params: Any, source: str) -> tuple[int, list[float], datetime]:
    if not isinstance(params, dict):
        raise CheckError(f"{source} 参数缺失（需要 window_seconds/percentiles/bucket_origin）")
    missing = [key for key in REQUIRED_PARAM_KEYS if key not in params]
    if missing:
        raise CheckError(f"{source} 缺少参数：{', '.join(missing)}")
    window = params["window_seconds"]
    if not is_number(window) or window <= 0:
        raise CheckError(f"window_seconds 必须是正数：{window!r}")
    percentiles = params["percentiles"]
    if (
        not isinstance(percentiles, list)
        or not percentiles
        or any(not is_number(item) or item <= 0 or item > 100 for item in percentiles)
    ):
        raise CheckError(f"percentiles 必须是 (0,100] 内的数字列表：{percentiles!r}")
    try:
        origin = parse_utc(params["bucket_origin"], "bucket_origin")
    except ValueError as exc:
        raise CheckError(f"bucket_origin 无效：{exc}") from exc
    return int(window), [float(item) for item in percentiles], origin


def _derived_rates(metrics: dict[str, dict[str, Any]], section: dict[str, Any]) -> dict[str, Any]:
    roles = section["metric_roles"]
    derived: dict[str, Any] = {
        "request_total": None,
        "success_rate": None,
        "error_rate": None,
        "timeout_rate": None,
    }

    def total(name: str | None) -> float | None:
        if not name or name not in metrics:
            return None
        return float(metrics[name]["sum"])

    requests = total(roles.get("request_metric"))
    if requests is None:
        derived["rate_skipped_reason"] = "缺少 request_metric 对应样本"
        return derived
    derived["request_total"] = requests
    if requests == 0:
        derived["rate_skipped_reason"] = "窗口内请求数为 0，速率无定义"
        return derived
    derived["success_rate"] = round((total(roles.get("success_metric")) or 0.0) / requests, 6)
    derived["error_rate"] = round((total(roles.get("error_metric")) or 0.0) / requests, 6)
    derived["timeout_rate"] = round((total(roles.get("timeout_metric")) or 0.0) / requests, 6)
    return derived


def run_metrics(
    input_path: str,
    contract: dict[str, Any],
    params_path: str | None = None,
) -> dict[str, Any]:
    section = _validate_contract(contract)
    rows, fieldnames, header_params = load_csv_with_params(input_path, "指标 CSV")
    checks: list[dict[str, Any]] = []

    missing_cols = [column for column in section["required_columns"] if column not in fieldnames]
    if missing_cols:
        checks.append(check("fail", "required_columns", f"缺列：{', '.join(missing_cols)}"))
        checks.append(skipped("params", "缺必需列，跳过参数与聚合"))
        result = report("metrics", input_path, checks)
        result.update({"rows": 0, "windows": [], "gaps": [], "params_source": None})
        return result
    checks.append(check("pass", "required_columns", f"{len(rows)} 行，列齐全"))

    if params_path is not None:
        params = load_params_override(params_path, "指标参数")
        params_source = str(params_path)
    elif header_params is not None:
        params = header_params
        params_source = "csv_header_params"
    else:
        raise CheckError("指标参数缺失：需在 CSV 头写 `# params: {...}` 或传 --params <json>")

    window_seconds, percentiles, origin = _validate_params(params, f"指标参数（{params_source}）")
    checks.append(
        check(
            "pass",
            "params",
            f"window_seconds={window_seconds}, percentiles={percentiles}, source={params_source}",
        )
    )

    allowed_names = section.get("allowed_metric_names")
    allowed_set = set(allowed_names) if isinstance(allowed_names, list) and allowed_names else None
    metric_col = section["metric_roles"]["metric_name"]
    service_col = section["metric_roles"].get("service_column", "service")

    parsed_rows: list[dict[str, Any]] = []
    bad_rows: list[str] = []
    for index, row in enumerate(rows, start=1):
        try:
            ts = parse_utc(row.get("ts"), f"第 {index} 行 ts")
        except ValueError as exc:
            bad_rows.append(str(exc))
            continue
        value = row.get("value")
        try:
            number = float(value)
        except (TypeError, ValueError):
            bad_rows.append(f"第 {index} 行 value 不是数字：{value!r}")
            continue
        metric_name = row.get(metric_col)
        if allowed_set is not None and metric_name not in allowed_set:
            bad_rows.append(f"第 {index} 行 metric={metric_name!r} 不在 allowed_metric_names")
            continue
        parsed_rows.append(
            {
                "ts": ts,
                "metric": metric_name,
                "value": number,
                "service": row.get(service_col, ""),
            }
        )
    if bad_rows:
        checks.append(check("fail", "row_values", "; ".join(bad_rows[:6])))
        checks.append(skipped("aggregation", "存在非法行，跳过聚合"))
        result = report("metrics", input_path, checks)
        result.update({"rows": len(rows), "windows": [], "gaps": [], "params_source": params_source})
        return result
    checks.append(check("pass", "row_values", f"{len(parsed_rows)} 行均可解析"))

    if not parsed_rows:
        checks.append(skipped("aggregation", "没有指标样本"))
        result = report("metrics", input_path, checks)
        result.update({"rows": 0, "windows": [], "gaps": [], "params_source": params_source})
        return result

    buckets: dict[tuple[str, str, int], list[float]] = {}
    for row in parsed_rows:
        offset = (row["ts"] - origin).total_seconds()
        bucket_index = int(offset // window_seconds)
        buckets.setdefault((row["service"], row["metric"], bucket_index), []).append(row["value"])

    services: dict[str, set[int]] = {}
    for service, _metric, bucket_index in buckets:
        services.setdefault(service, set()).add(bucket_index)

    windows: list[dict[str, Any]] = []
    gaps: list[dict[str, Any]] = []
    for service in sorted(services):
        indices = services[service]
        for bucket_index in range(min(indices), max(indices) + 1):
            start = origin.timestamp() + bucket_index * window_seconds
            start_text = datetime.fromtimestamp(start, tz=origin.tzinfo).strftime("%Y-%m-%dT%H:%M:%SZ")
            end_text = datetime.fromtimestamp(start + window_seconds, tz=origin.tzinfo).strftime("%Y-%m-%dT%H:%M:%SZ")
            if bucket_index not in indices:
                gaps.append(
                    {
                        "service": service,
                        "bucket_index": bucket_index,
                        "window_start": start_text,
                        "window_end": end_text,
                        "reason": "窗口缺口：该窗口没有任何样本",
                    }
                )
                continue
            metric_summary: dict[str, dict[str, Any]] = {}
            for (bucket_service, metric_name, idx), values in buckets.items():
                if bucket_service == service and idx == bucket_index:
                    metric_summary[metric_name] = {
                        "count": len(values),
                        "sum": round(sum(values), 6),
                        "mean": round(sum(values) / len(values), 6),
                        "min": min(values),
                        "max": max(values),
                        "percentiles": {f"p{p:g}": percentile_nearest_rank(values, p) for p in percentiles},
                    }
            windows.append(
                {
                    "service": service,
                    "bucket_index": bucket_index,
                    "window_start": start_text,
                    "window_end": end_text,
                    "metrics": metric_summary,
                    "derived": _derived_rates(metric_summary, section),
                }
            )

    if gaps:
        checks.append(check("fail", "window_gaps", f"{len(gaps)} 个窗口缺口"))
    else:
        checks.append(check("pass", "window_gaps", "无窗口缺口"))

    result = report("metrics", input_path, checks)
    result.update(
        {
            "rows": len(parsed_rows),
            "window_seconds": window_seconds,
            "percentile_method": section["percentile_method"],
            "params_source": params_source,
            "windows": windows,
            "gaps": gaps,
        }
    )
    result["window_count"] = len(windows)
    return result
