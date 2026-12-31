"""进程与本机回环服务健康检查。

两种模式：
1. `--fixture`：读健康状态夹具（进程/端口/退出码/健康响应记录），做静态判定；
2. `--url`：只允许 http://127.0.0.1 或 http://localhost 的回环地址，发起一次真实 GET。
不访问外网，不调用模型/API。缺字段或契约缺项显式 skip/报错。
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any
from urllib.request import ProxyHandler

from common import (
    CheckError,
    check,
    load_json,
    report,
    require_keys,
    require_section,
    skipped,
)


def _health_rules(contract: dict[str, Any]) -> dict[str, Any]:
    sec = require_section(contract, "health")
    require_keys(
        sec,
        [
            "allowed_hosts",
            "expected_http_status",
            "expected_response_status",
            "required_health_path",
            "timeout_seconds",
            "max_latency_ms",
        ],
        "health",
    )
    return sec


def validate_loopback_url(url: str, allowed_hosts: list[str]) -> str:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "http":
        raise CheckError(f"仅支持 http 回环探测，收到 scheme={parsed.scheme!r}")
    if parsed.hostname not in allowed_hosts:
        raise CheckError(f"健康检查只允许本机回环地址 {allowed_hosts}，收到 {parsed.hostname!r}")
    return parsed.path or "/"


def probe_once(url: str, timeout: float) -> dict[str, Any]:
    start = time.perf_counter()
    # 显式禁用代理，避免系统代理把回环请求带出去。
    opener = urllib.request.build_opener(ProxyHandler({}))
    try:
        with opener.open(url, timeout=timeout) as response:
            raw = response.read().decode("utf-8", errors="replace")
            status = response.status
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace") if exc.fp else ""
        status = exc.code
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return {"reachable": False, "error": f"{type(exc).__name__}: {exc}", "latency_ms": None}
    latency_ms = round((time.perf_counter() - start) * 1000, 2)
    try:
        payload = json.loads(raw) if raw else {}
    except json.JSONDecodeError:
        payload = {}
    return {
        "reachable": True,
        "http_status": status,
        "response_status": payload.get("status") if isinstance(payload, dict) else None,
        "version": payload.get("version") if isinstance(payload, dict) else None,
        "latency_ms": latency_ms,
    }


def _fixture_checks(fixture: dict[str, Any], rules: dict[str, Any]) -> list[dict[str, Any]]:
    checks: list[dict[str, Any]] = []
    target = fixture.get("target")
    observed = fixture.get("observed")
    if not isinstance(target, dict) or not isinstance(observed, dict):
        return [skipped("health_fixture", "夹具缺少 target 或 observed 对象，无法判定；这是夹具缺字段，不是通过")]
    required_target = ["host", "port", "expected_version"]
    required_observed = [
        "process_running",
        "pid",
        "listening_port",
        "health_endpoint",
        "http_status",
        "response_status",
        "version",
        "exit_code",
    ]
    missing = [f"target.{key}" for key in required_target if key not in target]
    missing += [f"observed.{key}" for key in required_observed if key not in observed]
    if missing:
        return [skipped("health_fixture", f"夹具缺字段：{', '.join(missing)}")]

    allowed_hosts = [str(h) for h in rules["allowed_hosts"]]
    host = target["host"]
    if host not in allowed_hosts:
        checks.append(check("fail", "loopback_only", detail=f"target.host={host!r} 不是回环地址 {allowed_hosts}"))
    else:
        checks.append(check("pass", "loopback_only", detail=f"host={host}"))

    running = observed.get("process_running")
    if running is True:
        checks.append(check("pass", "process_running", detail=f"pid={observed.get('pid')}"))
    else:
        exit_code = observed.get("exit_code")
        reason = f"进程未运行，exit_code={exit_code!r}"
        if exit_code is None or exit_code == 0:
            reason += "（未运行却没有非零退出码，需查启动日志）"
        checks.append(check("fail", "process_running", detail=reason))

    target_port = target["port"]
    listening = observed.get("listening_port")
    if listening == target_port:
        checks.append(check("pass", "port_match", detail=f"port={target_port}"))
    else:
        checks.append(
            check("fail", "port_match", detail=f"期望端口 {target_port}，实际监听 {listening!r}；查端口被占或旧进程")
        )

    endpoint = observed.get("health_endpoint")
    if endpoint == rules["required_health_path"]:
        checks.append(check("pass", "health_endpoint", detail=f"endpoint={endpoint}"))
    else:
        checks.append(
            check("fail", "health_endpoint", detail=f"期望 {rules['required_health_path']}，实际 {endpoint!r}")
        )

    status = observed.get("http_status")
    if status == rules["expected_http_status"]:
        checks.append(check("pass", "http_status", detail=f"status={status}"))
    else:
        detail = f"期望 {rules['expected_http_status']}，实际 {status!r}；502/503 先查上游进程与端口"
        checks.append(check("fail", "http_status", detail=detail))

    response_status = observed.get("response_status")
    if response_status == rules["expected_response_status"]:
        checks.append(check("pass", "response_status", detail=f"status={response_status}"))
    else:
        detail = f"期望 {rules['expected_response_status']}，实际 {response_status!r}"
        checks.append(check("fail", "response_status", detail=detail))

    version = observed.get("version")
    expected_version = target.get("expected_version")
    if version == expected_version:
        checks.append(check("pass", "version_match", detail=f"version={version}"))
    else:
        checks.append(
            check(
                "fail",
                "version_match",
                detail=f"期望版本 {expected_version!r}，实际 {version!r}；旧进程未停会导致版本没切换",
            )
        )

    latency = observed.get("latency_ms")
    if isinstance(latency, (int, float)) and not isinstance(latency, bool):
        if latency <= rules["max_latency_ms"]:
            checks.append(check("pass", "latency", detail=f"latency_ms={latency} ≤ {rules['max_latency_ms']}"))
        else:
            checks.append(check("fail", "latency", detail=f"latency_ms={latency} > {rules['max_latency_ms']}"))
    else:
        checks.append(skipped("latency", "夹具未记录 latency_ms，跳过延迟检查"))
    return checks


def run_health(
    fixture_path: str | Path | None,
    url: str | None,
    contract: dict[str, Any],
) -> dict[str, Any]:
    rules = _health_rules(contract)
    if fixture_path is None and url is None:
        raise CheckError("health 需要 --fixture 或 --url 二选一")
    if fixture_path is not None and url is not None:
        raise CheckError("health 的 --fixture 与 --url 不能同时给出")
    if fixture_path is not None:
        fixture = load_json(fixture_path, "健康状态夹具")
        checks = _fixture_checks(fixture, rules)
        return report("health", fixture_path, checks)

    allowed_hosts = [str(h) for h in rules["allowed_hosts"]]
    assert url is not None
    path = validate_loopback_url(url, allowed_hosts)
    result = probe_once(url, float(rules["timeout_seconds"]))
    checks: list[dict[str, Any]] = []
    if not result.get("reachable"):
        checks.append(
            check("fail", "reachable", detail=f"回环探测失败：{result.get('error')}；先查进程是否启动、端口是否在听")
        )
        return report("health", url, checks)
    checks.append(check("pass", "reachable", detail=f"url={url}"))
    if path != rules["required_health_path"]:
        checks.append(check("fail", "health_endpoint", detail=f"请求路径 {path} 不是 {rules['required_health_path']}"))
    else:
        checks.append(check("pass", "health_endpoint", detail=f"endpoint={path}"))
    if result["http_status"] == rules["expected_http_status"]:
        checks.append(check("pass", "http_status", detail=f"status={result['http_status']}"))
    else:
        detail = f"期望 {rules['expected_http_status']}，实际 {result['http_status']}"
        checks.append(check("fail", "http_status", detail=detail))
    if result.get("response_status") == rules["expected_response_status"]:
        checks.append(check("pass", "response_status", detail="ok"))
    else:
        checks.append(check("fail", "response_status", detail=f"实际响应 status={result.get('response_status')!r}"))
    latency = result.get("latency_ms")
    if isinstance(latency, (int, float)) and latency <= rules["max_latency_ms"]:
        checks.append(check("pass", "latency", detail=f"latency_ms={latency} ≤ {rules['max_latency_ms']}"))
    else:
        checks.append(check("fail", "latency", detail=f"latency_ms={latency} > {rules['max_latency_ms']}"))
    out = report("health", url, checks)
    out["probe"] = result
    return out
