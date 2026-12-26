"""部署配置契约校验：必填、类型与范围、组合约束、密钥只写引用名、健康/就绪端点、日志/指标字段。

配置校验只回答“配置清单写对没有”，不是模型已加载，也不是真实引擎已启动。
可选段（如 metric_fields）缺失时显式 skip 并写原因；必需项缺失或违反约束则 fail。
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from common import (
    CheckError,
    check,
    compile_patterns,
    find_placeholders,
    get_path,
    is_number,
    load_json,
    report,
    require_keys,
    require_section,
    scan_patterns,
    skipped,
)


def _config_rules(contract: dict[str, Any]) -> dict[str, Any]:
    sec = require_section(contract, "config")
    require_keys(
        sec,
        [
            "required_fields",
            "required_endpoint_fields",
            "max_model_len_field",
            "max_output_tokens_field",
            "max_concurrency_field",
            "queue_limit_field",
            "listen_port_field",
            "listen_port_range",
            "timeout_fields",
            "total_timeout_field",
            "max_retries_field",
            "backoff_field",
            "ready_timeout_field",
            "expected_load_time_field",
            "secret_ref_fields",
            "ref_name_pattern",
            "plaintext_secret_patterns",
            "required_log_fields",
            "placeholder_values",
        ],
        "config",
    )
    for list_key in (
        "required_fields",
        "required_endpoint_fields",
        "timeout_fields",
        "secret_ref_fields",
        "required_log_fields",
        "plaintext_secret_patterns",
        "placeholder_values",
    ):
        value = sec[list_key]
        if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
            raise CheckError(f"契约 config.{list_key} 必须是字符串列表")
    return sec


def _positive_number(value: Any) -> bool:
    return is_number(value) and value > 0


def _is_whole(value: Any) -> bool:
    return is_number(value) and float(value) == int(float(value))


def run_config(config_path: str | Path, contract: dict[str, Any]) -> dict[str, Any]:
    rules = _config_rules(contract)
    config = load_json(config_path, "部署配置")
    checks: list[dict[str, Any]] = []

    placeholder_values = [str(item) for item in rules["placeholder_values"]]
    ref_compiled = compile_patterns([str(rules["ref_name_pattern"])], "config.ref_name_pattern")[0]
    plaintext_patterns = compile_patterns(rules["plaintext_secret_patterns"], "config.plaintext_secret_patterns")

    # 1. 必填字段（支持点号路径，如 endpoints.liveness_path）
    required_fields = [str(item) for item in rules["required_fields"]]
    endpoint_fields = [str(item) for item in rules["required_endpoint_fields"]]
    all_required = [*required_fields, *[f"endpoints.{name}" for name in endpoint_fields]]
    missing = []
    for dotted in all_required:
        exists, value = get_path(config, dotted)
        if not exists or value in (None, "", [], {}):
            missing.append(dotted)
    if missing:
        checks.append(check("fail", "required_fields", detail=f"部署配置缺少必填字段：{', '.join(missing)}"))
    else:
        checks.append(check("pass", "required_fields", detail=f"{len(all_required)} 个必填字段齐全"))

    # 2. 占位值：配置里不应残留占位值
    placeholders_hit = find_placeholders(config, placeholder_values)
    if placeholders_hit:
        checks.append(check("fail", "placeholders", detail=f"配置仍含占位值：{'; '.join(placeholders_hit[:5])}"))
    else:
        checks.append(check("pass", "placeholders", detail="配置未残留占位值"))

    # 3. 数值范围
    _, max_len = get_path(config, str(rules["max_model_len_field"]))
    _, max_out = get_path(config, str(rules["max_output_tokens_field"]))
    _, max_conc = get_path(config, str(rules["max_concurrency_field"]))
    _, queue_limit = get_path(config, str(rules["queue_limit_field"]))
    _, max_retries = get_path(config, str(rules["max_retries_field"]))
    _, backoff = get_path(config, str(rules["backoff_field"]))
    _, total_timeout = get_path(config, str(rules["total_timeout_field"]))
    _, ready_timeout = get_path(config, str(rules["ready_timeout_field"]))
    _, load_time = get_path(config, str(rules["expected_load_time_field"]))

    if not _positive_number(max_len):
        checks.append(check("fail", "max_model_len", detail=f"{rules['max_model_len_field']}={max_len!r} 必须是正数"))
    else:
        checks.append(check("pass", "max_model_len", detail=f"max_model_len={max_len}"))

    if not _positive_number(max_out):
        out_detail = f"{rules['max_output_tokens_field']}={max_out!r} 必须是正数"
        checks.append(check("fail", "max_output_tokens", detail=out_detail))
    else:
        checks.append(check("pass", "max_output_tokens", detail=f"max_output_tokens={max_out}"))

    # 4. 组合约束：最大输出 <= 上下文上限
    if _positive_number(max_len) and _positive_number(max_out):
        if float(max_out) > float(max_len):
            checks.append(
                check(
                    "fail",
                    "max_output_within_context",
                    detail=f"最大输出 {max_out} > 上下文上限 {max_len}，请求会被上下文截断",
                )
            )
        else:
            checks.append(
                check(
                    "pass",
                    "max_output_within_context",
                    detail=f"max_output_tokens={max_out} <= max_model_len={max_len}",
                )
            )
    else:
        checks.append(skipped("max_output_within_context", "上下文或最大输出不是正数，未核对组合约束"))

    if not _is_whole(max_conc) or max_conc < 1:
        checks.append(
            check("fail", "max_concurrency", detail=f"{rules['max_concurrency_field']}={max_conc!r} 必须是 >= 1 的整数")
        )
    else:
        checks.append(check("pass", "max_concurrency", detail=f"max_concurrency={int(max_conc)}"))

    if not _is_whole(queue_limit) or queue_limit < 0:
        checks.append(
            check("fail", "queue_limit", detail=f"{rules['queue_limit_field']}={queue_limit!r} 必须是 >= 0 的整数")
        )
    else:
        checks.append(check("pass", "queue_limit", detail=f"queue_limit={int(queue_limit)}"))

    _, listen_port = get_path(config, str(rules["listen_port_field"]))
    port_range = rules["listen_port_range"]
    if (
        not isinstance(port_range, list)
        or len(port_range) != 2
        or any(not _is_whole(item) for item in port_range)
        or int(port_range[0]) >= int(port_range[1])
    ):
        raise CheckError("契约 config.listen_port_range 必须是 [下限, 上限] 且下限 < 上限")
    if not _is_whole(listen_port) or not int(port_range[0]) <= listen_port <= int(port_range[1]):
        checks.append(
            check(
                "fail",
                "listen_port",
                detail=f"{rules['listen_port_field']}={listen_port!r} 必须是 {port_range[0]}–{port_range[1]} 的整数",
            )
        )
    else:
        checks.append(check("pass", "listen_port", detail=f"listen_port={listen_port}"))

    timeout_problems: list[str] = []
    for field in [str(item) for item in rules["timeout_fields"]]:
        exists, value = get_path(config, field)
        if not exists or not _positive_number(value):
            timeout_problems.append(f"{field}={value!r}")
    if timeout_problems:
        checks.append(check("fail", "timeouts", detail=f"超时项必须是正数：{', '.join(timeout_problems)}"))
    else:
        checks.append(check("pass", "timeouts", detail=f"{len(rules['timeout_fields'])} 个超时项均为正数"))

    if not _is_whole(max_retries) or max_retries < 0:
        checks.append(
            check("fail", "max_retries", detail=f"{rules['max_retries_field']}={max_retries!r} 必须是 >= 0 的整数")
        )
    else:
        checks.append(check("pass", "max_retries", detail=f"max_retries={int(max_retries)}"))

    if not _positive_number(backoff):
        checks.append(check("fail", "backoff", detail=f"{rules['backoff_field']}={backoff!r} 必须是正数"))
    else:
        checks.append(check("pass", "backoff", detail=f"backoff_s={backoff}"))

    # 5. 组合约束：重试退避线性下界不能超过整体超时（未含指数退避）
    if _is_whole(max_retries) and max_retries >= 0 and _positive_number(backoff) and _positive_number(total_timeout):
        retry_budget = int(max_retries) * float(backoff)
        if retry_budget >= float(total_timeout):
            checks.append(
                check(
                    "fail",
                    "retry_budget_vs_timeout",
                    detail=(
                        f"重试 {int(max_retries)} 次 × 退避 {backoff}s = {retry_budget:g}s（线性下界），"
                        f"不短于整体超时 {total_timeout}s；调用方等不到重试结果就会先超时；"
                        f"未含指数退避，指数下界需人工核对"
                    ),
                )
            )
        else:
            checks.append(
                check(
                    "pass",
                    "retry_budget_vs_timeout",
                    detail=f"重试退避线性下界 {retry_budget:g}s < 整体超时 {total_timeout}s（未含指数退避，指数下界需人工核对）",
                )
            )
    else:
        checks.append(skipped("retry_budget_vs_timeout", "重试次数、退避或整体超时不是有效数值，未核对组合约束"))

    # 6. 组合约束：就绪等待 >= 加载时间预期
    if _positive_number(ready_timeout) and _positive_number(load_time):
        if float(ready_timeout) < float(load_time):
            checks.append(
                check(
                    "fail",
                    "readiness_timeout_vs_load",
                    detail=f"就绪等待 {ready_timeout}s < 加载时间预期 {load_time}s；模型未加载完就被判不可用或反复重启",
                )
            )
        else:
            checks.append(
                check(
                    "pass",
                    "readiness_timeout_vs_load",
                    detail=f"就绪等待 {ready_timeout}s >= 加载时间预期 {load_time}s",
                )
            )
    else:
        checks.append(
            check(
                "fail",
                "readiness_timeout_vs_load",
                detail=(
                    f"{rules['ready_timeout_field']}={ready_timeout!r} 或 "
                    f"{rules['expected_load_time_field']}={load_time!r} 不是正数"
                ),
            )
        )

    # 7. 密钥只写引用名 + 明文扫描
    secret_refs = config.get("secret_refs")
    if not isinstance(secret_refs, dict):
        checks.append(check("fail", "secret_refs", detail="缺少 secret_refs 对象（密钥只能写引用名）"))
    else:
        problems: list[str] = []
        required_refs = [str(item) for item in rules["secret_ref_fields"]]
        for name in required_refs:
            ref_value = secret_refs.get(name)
            if not isinstance(ref_value, str) or not ref_value:
                problems.append(f"缺少引用 {name}")
            elif not ref_compiled.match(ref_value):
                problems.append(f"{name}={ref_value!r} 不是合法的环境变量引用名，疑似直接写了值")
        extra_bad = [
            f"{key}={value!r}"
            for key, value in secret_refs.items()
            if key not in required_refs and (not isinstance(value, str) or not ref_compiled.match(value))
        ]
        problems.extend(extra_bad)
        if problems:
            checks.append(check("fail", "secret_refs", detail="；".join(problems)))
        else:
            checks.append(check("pass", "secret_refs", detail="密钥引用名齐全且格式合法"))

    hits = scan_patterns(config, plaintext_patterns)
    if hits:
        checks.append(check("fail", "plaintext_secret_scan", detail="；".join(hits[:5])))
    else:
        checks.append(check("pass", "plaintext_secret_scan", detail="配置未命中明文密钥样式"))

    # 8. 健康/就绪端点：都必须给具体路径且不能相同
    endpoint_problems: list[str] = []
    paths: dict[str, Any] = {}
    for name in endpoint_fields:
        exists, path_value = get_path(config, f"endpoints.{name}")
        if not exists or not isinstance(path_value, str) or not path_value.startswith("/") or path_value == "/":
            endpoint_problems.append(f"endpoints.{name}={path_value!r} 必须是 / 开头的具体路径")
        else:
            paths[name] = path_value
    if endpoint_problems:
        checks.append(check("fail", "endpoints", detail="；".join(endpoint_problems)))
    elif len(set(paths.values())) < len(paths):
        checks.append(check("fail", "endpoints", detail="健康与就绪端点路径相同，无法区分进程存活与模型可服务"))
    else:
        detail = "，".join(f"{name}={value}" for name, value in paths.items())
        checks.append(check("pass", "endpoints", detail=f"健康/就绪端点已区分：{detail}"))

    # 9. 日志字段
    log_fields = config.get("log_fields")
    required_log = [str(f) for f in rules["required_log_fields"]]
    if not isinstance(log_fields, list):
        checks.append(check("fail", "log_fields", detail="缺少 log_fields 列表"))
    else:
        lower = {str(f).lower() for f in log_fields}
        miss_log = [f for f in required_log if f.lower() not in lower]
        if miss_log:
            checks.append(check("fail", "log_fields", detail=f"日志字段缺少：{', '.join(miss_log)}"))
        else:
            checks.append(check("pass", "log_fields", detail="日志字段齐全"))

    # 10. 指标字段（可选段：缺省时显式 skip，不静默通过）
    optional_metrics = config.get("metric_fields")
    if optional_metrics is None:
        checks.append(skipped("metric_fields", "配置未提供 metric_fields；指标字段属可选段，需在监控接口补齐"))
    elif not isinstance(optional_metrics, list) or not optional_metrics:
        checks.append(check("fail", "metric_fields", detail="metric_fields 必须是非空列表"))
    else:
        checks.append(check("pass", "metric_fields", detail=f"{len(optional_metrics)} 个指标字段"))

    return report("config", config_path, checks)
