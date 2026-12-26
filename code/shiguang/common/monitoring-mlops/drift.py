"""drift：数据漂移与数据质量检查（PSI、缺失率变化、未见过类别、分位变化、延迟标签）。

分桶规则、基线特征列、阈值、最小样本数全部来自基线夹具的 `# params: {...}` 头或调用方显式参数；
契约不内置默认分桶或阈值。样本不足、缺标签时对应检查 skip 并写原因，skip 不算通过；
分布差异超阈值时输出 `review_required=true`（只触发复核，不等于自动重训）。
"""

from __future__ import annotations

import math
from typing import Any

from common import (
    CheckError,
    check,
    is_number,
    is_text,
    load_csv_with_params,
    load_json,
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
    "required_param_keys",
    "supported_bin_types",
    "drift_metric",
    "supported_metrics",
    "optional_label_fields",
]
REQUIRED_PARAM_KEYS = [
    "feature_columns",
    "bin_rule",
    "psi_threshold",
    "min_samples",
    "quantiles",
    "null_rate_delta_threshold",
    "unseen_rate_threshold",
    "empty_bin_epsilon",
]


def _validate_contract(contract: dict[str, Any]) -> dict[str, Any]:
    section = require_section(contract, "drift")
    require_keys(section, REQUIRED_CONTRACT_KEYS, "drift")
    if section["drift_metric"] not in section["supported_metrics"]:
        raise CheckError(f"契约 drift.drift_metric 不在 supported_metrics 内：{section['drift_metric']!r}")
    if section["drift_metric"] != "psi":
        raise CheckError("契约 drift.drift_metric 当前只支持 psi")
    return section


def _validate_params(params: Any, contract_section: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(params, dict):
        raise CheckError("漂移参数缺失：需在基线 CSV 头写 `# params: {...}` 或传 --params <json>")
    missing = [key for key in REQUIRED_PARAM_KEYS if key not in params]
    if missing:
        raise CheckError(f"漂移参数缺少：{', '.join(missing)}")
    features = params["feature_columns"]
    if not isinstance(features, list) or not features or any(not is_text(item) for item in features):
        raise CheckError("feature_columns 必须是非空字符串列表")
    bin_rule = params["bin_rule"]
    if not isinstance(bin_rule, dict):
        raise CheckError("bin_rule 必须是对象（每个特征一份分桶规则）")
    for feature in features:
        if feature not in bin_rule:
            raise CheckError(f"特征 {feature} 缺少分桶规则 bin_rule")
        rule = bin_rule[feature]
        if not isinstance(rule, dict) or rule.get("type") not in contract_section["supported_bin_types"]:
            raise CheckError(f"特征 {feature} 的 bin_rule.type 不支持：{rule!r}")
        if rule["type"] == "numeric":
            edges = rule.get("edges")
            if (
                not isinstance(edges, list)
                or len(edges) < 2
                or any(not is_number(item) for item in edges)
                or any(edges[i] >= edges[i + 1] for i in range(len(edges) - 1))
            ):
                raise CheckError(f"特征 {feature} 的 numeric edges 必须是严格升序数字列表（至少 2 个）")
        elif rule["type"] == "categorical":
            categories = rule.get("categories")
            if not isinstance(categories, list) or not categories or any(not isinstance(c, str) for c in categories):
                raise CheckError(f"特征 {feature} 的 categorical categories 必须是非空字符串列表")
    for key in ("psi_threshold", "null_rate_delta_threshold", "unseen_rate_threshold"):
        if not is_number(params[key]) or params[key] < 0:
            raise CheckError(f"{key} 必须是非负数字")
    epsilon = params["empty_bin_epsilon"]
    if not is_number(epsilon) or not 0 < epsilon < 0.5:
        raise CheckError("empty_bin_epsilon 必须在 (0,0.5) 内")
    if not is_number(params["min_samples"]) or params["min_samples"] < 1:
        raise CheckError("min_samples 必须是正整数")
    quantiles = params["quantiles"]
    if (
        not isinstance(quantiles, list)
        or not quantiles
        or any(not is_number(item) or item <= 0 or item > 100 for item in quantiles)
    ):
        raise CheckError("quantiles 必须是 (0,100] 内的数字列表")
    optional_shift = params.get("quantile_shift_threshold")
    if optional_shift is not None and (not is_number(optional_shift) or optional_shift < 0):
        raise CheckError("quantile_shift_threshold 必须是非负数字")
    return params


def _numeric_values(rows: list[dict[str, str]], column: str) -> tuple[list[float], int, list[str]]:
    values: list[float] = []
    nulls = 0
    errors: list[str] = []
    for index, row in enumerate(rows, start=1):
        raw = row.get(column)
        if raw is None or raw.strip() == "":
            nulls += 1
            continue
        try:
            values.append(float(raw))
        except ValueError:
            errors.append(f"第 {index} 行 {column}={raw!r} 不是数字")
    return values, nulls, errors


def _numeric_hist(values: list[float], edges: list[float]) -> list[float]:
    counts = [0.0] * (len(edges) - 1 + 1)  # 最后一桶为 out_of_range
    for value in values:
        placed = False
        for i in range(len(edges) - 1):
            low, high = edges[i], edges[i + 1]
            if (low <= value < high) or (i == len(edges) - 2 and low <= value <= high):
                counts[i] += 1
                placed = True
                break
        if not placed:
            counts[-1] += 1
    return counts


def _binary_probs(values: list[str], categories: list[str]) -> tuple[list[float], float]:
    """类别桶：各已知类别 + 未见过类别 + 空值桶；空值不算未见过类别，但仍参与 PSI 占比。"""
    non_empty = [value for value in values if value != ""]
    unseen = sum(1 for value in non_empty if value not in categories)
    empty = sum(1 for value in values if value == "")
    counts = [float(sum(1 for value in values if value == category)) for category in categories]
    counts.append(float(unseen))
    counts.append(float(empty))
    unseen_rate = unseen / len(non_empty) if non_empty else 0.0
    return counts, unseen_rate


def _psi(base_counts: list[float], cur_counts: list[float], epsilon: float) -> tuple[float, list[dict[str, Any]]]:
    base_total = sum(base_counts)
    cur_total = sum(cur_counts)
    if base_total <= 0 or cur_total <= 0:
        raise CheckError("空分布无法计算 PSI")
    details: list[dict[str, Any]] = []
    psi = 0.0
    for index, (base_count, cur_count) in enumerate(zip(base_counts, cur_counts)):
        base_pct = base_count / base_total
        cur_pct = cur_count / cur_total
        base_adj = base_pct if base_pct > 0 else epsilon
        cur_adj = cur_pct if cur_pct > 0 else epsilon
        contribution = (cur_adj - base_adj) * math.log(cur_adj / base_adj)
        psi += contribution
        details.append(
            {
                "bin": index,
                "baseline_pct": round(base_pct, 6),
                "current_pct": round(cur_pct, 6),
                "smoothed": bool(base_pct == 0 or cur_pct == 0),
                "contribution": round(contribution, 6),
            }
        )
    return round(psi, 6), details


def _quantile_shift(
    base_values: list[float],
    cur_values: list[float],
    quantiles: list[float],
) -> dict[str, Any]:
    if not base_values or not cur_values:
        return {"status": "skip", "reason": "基线或当前该特征无非空数值，无法比较分位"}
    baseline = {f"p{q:g}": percentile_nearest_rank(base_values, q) for q in quantiles}
    current = {f"p{q:g}": percentile_nearest_rank(cur_values, q) for q in quantiles}
    delta = {key: round(current[key] - baseline[key], 6) for key in baseline}
    return {"status": "ok", "baseline": baseline, "current": current, "delta": delta}


def _check_label_quality(labels_path: str, feature_rows_count: int) -> dict[str, Any]:
    doc = load_json(labels_path, "标签夹具")
    for key in ("label_field", "as_of", "records", "max_label_delay_s", "min_label_coverage"):
        if key not in doc:
            raise CheckError(f"标签夹具缺少字段：{key}")
    records = doc["records"]
    if not isinstance(records, list):
        raise CheckError("标签夹具 records 必须是列表")
    if not records:
        return {"status": "skip", "reason": "标签夹具没有记录", "coverage": None}
    try:
        as_of = parse_utc(doc["as_of"], "as_of")
    except ValueError as exc:
        raise CheckError(f"标签夹具 as_of 无效：{exc}") from exc
    labeled = 0
    delayed = 0
    missing = 0
    not_yet_arrived = 0
    for index, item in enumerate(records, start=1):
        if not isinstance(item, dict) or any(key not in item for key in ("record_id", "observed_at")):
            raise CheckError(f"标签记录第 {index} 条缺 record_id/observed_at")
        try:
            observed_at = parse_utc(item["observed_at"], "observed_at")
        except ValueError as exc:
            raise CheckError(str(exc)) from exc
        label_at = item.get("label_at")
        if label_at is None:
            if doc.get("label_field") not in item or item.get(doc["label_field"]) is None:
                missing += 1
                continue
            not_yet_arrived += 1
            continue
        try:
            label_dt = parse_utc(label_at, "label_at")
        except ValueError as exc:
            raise CheckError(str(exc)) from exc
        if label_dt > as_of:
            not_yet_arrived += 1
            continue
        labeled += 1
        if (label_dt - observed_at).total_seconds() > doc["max_label_delay_s"]:
            delayed += 1
    total = len(records)
    coverage = round(labeled / total, 6)
    result: dict[str, Any] = {
        "label_field": doc["label_field"],
        "as_of": doc["as_of"],
        "total": total,
        "labeled": labeled,
        "delayed": delayed,
        "missing": missing,
        "not_yet_arrived": not_yet_arrived,
        "coverage": coverage,
        "min_label_coverage": doc["min_label_coverage"],
        "max_label_delay_s": doc["max_label_delay_s"],
        "records_in_drift_table": feature_rows_count,
        "quality_conclusion": None,
    }
    if coverage < doc["min_label_coverage"]:
        result["status"] = "skip"
        result["reason"] = (
            f"标签覆盖率 {coverage} 低于 min_label_coverage={doc['min_label_coverage']}"
            f"（延迟 {delayed}、缺失 {missing}、未到达 {not_yet_arrived}）；标签延迟或缺失，不能下最终质量结论"
        )
    else:
        result["status"] = "ok"
    return result


def run_drift(
    baseline_path: str,
    current_path: str,
    contract: dict[str, Any],
    params_path: str | None = None,
    labels_path: str | None = None,
) -> dict[str, Any]:
    section = _validate_contract(contract)
    base_rows, base_fields, header_params = load_csv_with_params(baseline_path, "基线特征表")
    cur_rows, cur_fields, _cur_params = load_csv_with_params(current_path, "当前特征表")
    checks: list[dict[str, Any]] = []

    missing_base = [column for column in section["required_columns"] if column not in base_fields]
    missing_cur = [column for column in section["required_columns"] if column not in cur_fields]
    if missing_base or missing_cur:
        detail = []
        if missing_base:
            detail.append(f"基线缺列：{', '.join(missing_base)}")
        if missing_cur:
            detail.append(f"当前缺列：{', '.join(missing_cur)}")
        checks.append(check("fail", "required_columns", "; ".join(detail)))
        checks.append(skipped("features", "必需列缺失，跳过漂移检查"))
        result = report("drift", current_path, checks)
        result.update({"features": [], "review_required": False, "label_quality": None})
        return result

    if params_path is not None:
        params = load_params_override(params_path, "漂移参数")
        params_source = str(params_path)
    elif header_params is not None:
        params = header_params
        params_source = "baseline_csv_header_params"
    else:
        raise CheckError("漂移参数缺失：需在基线 CSV 头写 `# params: {...}` 或传 --params <json>")
    params = _validate_params(params, section)
    checks.append(check("pass", "required_columns", f"基线 {len(base_rows)} 行、当前 {len(cur_rows)} 行"))
    checks.append(check("pass", "params", f"参数来源 {params_source}"))

    features = params["feature_columns"]
    missing_features = [f for f in features if f not in base_fields]
    if missing_features:
        raise CheckError(f"feature_columns 中的列不在基线表中：{', '.join(missing_features)}")
    missing_current_features = [f for f in features if f not in cur_fields]
    if missing_current_features:
        checks.append(check("fail", "feature_columns", f"当前表缺特征列：{', '.join(missing_current_features)}"))
        checks.append(skipped("features", "当前表缺特征列，跳过漂移检查"))
        result = report("drift", current_path, checks)
        result.update({"features": [], "review_required": False, "label_quality": None})
        return result

    percentiles = [float(item) for item in params["quantiles"]]
    epsilon = float(params["empty_bin_epsilon"])
    min_samples = int(params["min_samples"])
    enough = len(cur_rows) >= min_samples and len(base_rows) >= min_samples
    if not enough:
        checks.append(
            skipped(
                "min_samples",
                f"当前 {len(cur_rows)} 行、基线 {len(base_rows)} 行，低于 min_samples={min_samples}；样本不足，不做漂移判定",
            )
        )

    feature_results: list[dict[str, Any]] = []
    review_required = False
    for feature in features:
        rule = params["bin_rule"][feature]
        entry: dict[str, Any] = {
            "feature": feature,
            "bin_type": rule["type"],
            "status": "skip",
            "reason": "",
        }
        if not enough:
            entry["reason"] = (
                f"样本不足（current={len(cur_rows)}, baseline={len(base_rows)}, min_samples={min_samples}）"
            )
            checks.append(skipped(f"feature:{feature}", entry["reason"]))
            feature_results.append(entry)
            continue
        if rule["type"] == "numeric":
            base_values, base_null, base_errors = _numeric_values(base_rows, feature)
            cur_values, cur_null, cur_errors = _numeric_values(cur_rows, feature)
            if base_errors or cur_errors:
                entry["status"] = "fail"
                entry["reason"] = "; ".join((base_errors + cur_errors)[:4])
                checks.append(check("fail", f"feature:{feature}", entry["reason"]))
                feature_results.append(entry)
                review_required = True
                continue
            base_hist = _numeric_hist(base_values, [float(x) for x in rule["edges"]])
            cur_hist = _numeric_hist(cur_values, [float(x) for x in rule["edges"]])
            psi, details = _psi(base_hist, cur_hist, epsilon)
            unseen_rate = 0.0
            q_shift = _quantile_shift(base_values, cur_values, percentiles)
            base_null_rate = base_null / len(base_rows)
            cur_null_rate = cur_null / len(cur_rows)
            entry.update(
                {
                    "psi": psi,
                    "psi_threshold": params["psi_threshold"],
                    "bin_details": details,
                    "null_rate_baseline": round(base_null_rate, 6),
                    "null_rate_current": round(cur_null_rate, 6),
                    "null_rate_delta": round(cur_null_rate - base_null_rate, 6),
                    "null_rate_delta_threshold": params["null_rate_delta_threshold"],
                    "unseen_category_rate": None,
                    "unseen_rate_threshold": None,
                    "quantile_shift": q_shift,
                    "n_baseline": len(base_values),
                    "n_current": len(cur_values),
                }
            )
            violations = []
            if psi > params["psi_threshold"]:
                violations.append(f"PSI {psi} > 阈值 {params['psi_threshold']}")
            if abs(cur_null_rate - base_null_rate) > params["null_rate_delta_threshold"]:
                violations.append(
                    f"缺失率变化 {round(cur_null_rate - base_null_rate, 6)} 超过阈值 {params['null_rate_delta_threshold']}"
                )
            shift_threshold = params.get("quantile_shift_threshold")
            if shift_threshold is not None and q_shift.get("status") == "ok":
                worst = max(abs(value) for value in q_shift["delta"].values())
                if worst > shift_threshold:
                    violations.append(f"分位变化 {worst} 超过阈值 {shift_threshold}")
            if violations:
                entry["status"] = "fail"
                entry["reason"] = "触发复核（review_required）：" + "；".join(violations)
                review_required = True
                checks.append(check("fail", f"feature:{feature}", entry["reason"]))
            else:
                entry["status"] = "pass"
                entry["reason"] = "未超阈值"
                checks.append(check("pass", f"feature:{feature}", f"PSI={psi}"))
        else:
            categories = list(rule["categories"])
            base_values = [(row.get(feature) or "").strip() for row in base_rows]
            cur_values = [(row.get(feature) or "").strip() for row in cur_rows]
            base_hist, _ = _binary_probs(base_values, categories)
            cur_hist, unseen_rate = _binary_probs(cur_values, categories)
            psi, details = _psi(base_hist, cur_hist, epsilon)
            base_null = sum(1 for value in base_values if value == "")
            cur_null = sum(1 for value in cur_values if value == "")
            base_null_rate = base_null / len(base_rows)
            cur_null_rate = cur_null / len(cur_rows)
            entry.update(
                {
                    "psi": psi,
                    "psi_threshold": params["psi_threshold"],
                    "bin_details": [
                        {
                            "bin": categories[index]
                            if index < len(categories)
                            else ("__unseen__" if index == len(categories) else "__empty__"),
                            **detail,
                        }
                        for index, detail in enumerate(details)
                    ],
                    "null_rate_baseline": round(base_null_rate, 6),
                    "null_rate_current": round(cur_null_rate, 6),
                    "null_rate_delta": round(cur_null_rate - base_null_rate, 6),
                    "null_rate_delta_threshold": params["null_rate_delta_threshold"],
                    "unseen_category_rate": round(unseen_rate, 6),
                    "unseen_rate_threshold": params["unseen_rate_threshold"],
                    "quantile_shift": {"status": "skip", "reason": "类别特征不做分位比较"},
                    "n_baseline": len(base_values),
                    "n_current": len(cur_values),
                }
            )
            violations = []
            if psi > params["psi_threshold"]:
                violations.append(f"PSI {psi} > 阈值 {params['psi_threshold']}")
            if abs(cur_null_rate - base_null_rate) > params["null_rate_delta_threshold"]:
                violations.append(
                    f"缺失率变化 {round(cur_null_rate - base_null_rate, 6)} 超过阈值 {params['null_rate_delta_threshold']}"
                )
            if unseen_rate > params["unseen_rate_threshold"]:
                violations.append(f"未见过类别占比 {round(unseen_rate, 6)} 超过阈值 {params['unseen_rate_threshold']}")
            if violations:
                entry["status"] = "fail"
                entry["reason"] = "触发复核（review_required）：" + "；".join(violations)
                review_required = True
                checks.append(check("fail", f"feature:{feature}", entry["reason"]))
            else:
                entry["status"] = "pass"
                entry["reason"] = "未超阈值"
                checks.append(check("pass", f"feature:{feature}", f"PSI={psi}"))
        feature_results.append(entry)

    label_quality: dict[str, Any] | None = None
    if labels_path is not None:
        label_quality = _check_label_quality(labels_path, len(cur_rows))
        if label_quality["status"] == "ok":
            checks.append(check("pass", "label_quality", f"覆盖率 {label_quality['coverage']}"))
        else:
            checks.append(skipped("label_quality", label_quality["reason"]))
    else:
        label_quality = {
            "status": "skip",
            "reason": "未提供标签夹具（--labels）；延迟/缺失标签时不能下最终质量结论",
            "quality_conclusion": None,
        }
        checks.append(skipped("label_quality", label_quality["reason"]))

    result = report("drift", current_path, checks)
    result.update(
        {
            "baseline": str(baseline_path),
            "params_source": params_source,
            "drift_metric": section["drift_metric"],
            "features": feature_results,
            "review_required": review_required,
            "label_quality": label_quality,
            "example_notice": "示例参数，不是 SLO 承诺、不是实测、不是平台事故/读数",
        }
    )
    return result
