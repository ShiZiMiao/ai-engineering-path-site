"""反向代理与 HTTPS 配置静态校验。

读结构化的代理配置夹具（描述 domain/upstream/转发头/HTTPS 重定向/证书/续期/暴露端口），
按契约检查项逐条判定。它做静态校验，不是 nginx/Caddy 执行结果；
不连接真实域名、不读真实证书、不访问外网。
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from common import (
    CheckError,
    check,
    load_json,
    report,
    require_keys,
    require_section,
    skipped,
)


def _proxy_rules(contract: dict[str, Any]) -> dict[str, Any]:
    sec = require_section(contract, "proxy")
    require_keys(
        sec,
        [
            "expected_health_path",
            "required_forward_headers",
            "allowed_public_ports",
            "allowed_upstream_hosts",
            "placeholder_values",
        ],
        "proxy",
    )
    return sec


def run_proxy(proxy_path: str | Path, contract: dict[str, Any]) -> dict[str, Any]:
    rules = _proxy_rules(contract)
    fixture = load_json(proxy_path, "反向代理配置夹具")
    checks: list[dict[str, Any]] = []

    domain = fixture.get("domain")
    placeholders = [str(v) for v in rules["placeholder_values"]]
    if not isinstance(domain, str) or not domain.strip():
        checks.append(check("fail", "domain", detail="缺少 domain，用户入口无从指向"))
    elif domain in placeholders:
        checks.append(check("fail", "domain", detail=f"domain={domain!r} 是占位值，未替换为真实域名"))
    else:
        checks.append(check("pass", "domain", detail=f"domain={domain}"))

    upstream = fixture.get("upstream")
    if not isinstance(upstream, dict):
        checks.append(check("fail", "upstream", detail="缺少 upstream 对象；反向代理不知道把请求转给谁"))
    else:
        host = upstream.get("host")
        port = upstream.get("port")
        allowed_hosts = [str(h) for h in rules["allowed_upstream_hosts"]]
        host_ok = isinstance(host, str) and host in allowed_hosts
        port_ok = isinstance(port, int) and not isinstance(port, bool) and 1 <= port <= 65535
        if host_ok and port_ok:
            checks.append(check("pass", "upstream", detail=f"upstream={host}:{port}"))
        else:
            problems = []
            if not host_ok:
                problems.append(f"upstream.host={host!r} 不在允许列表 {allowed_hosts}")
            if not port_ok:
                problems.append(f"upstream.port={port!r} 不是合法端口")
            checks.append(check("fail", "upstream", detail="；".join(problems)))

    listen = fixture.get("listen")
    allowed_ports = [int(p) for p in rules["allowed_public_ports"]]
    if not isinstance(listen, list) or not listen:
        checks.append(check("fail", "listen", detail="缺少 listen 端口列表"))
    else:
        bad = [p for p in listen if p not in allowed_ports]
        if bad:
            checks.append(check("fail", "listen", detail=f"监听端口 {bad} 不在允许列表 {allowed_ports}"))
        elif 443 not in listen:
            checks.append(check("fail", "listen", detail="listen 未包含 443，HTTPS 无法终止"))
        else:
            checks.append(check("pass", "listen_ports", detail=f"listen={listen}"))

    headers = fixture.get("forward_headers")
    required_headers = [str(h) for h in rules["required_forward_headers"]]
    if not isinstance(headers, list):
        checks.append(check("fail", "forward_headers", detail="缺少 forward_headers 列表"))
    else:
        lower = {str(h).lower() for h in headers}
        missing = [h for h in required_headers if h.lower() not in lower]
        if missing:
            checks.append(check("fail", "forward_headers", detail=f"缺少转发头：{', '.join(missing)}"))
        else:
            checks.append(check("pass", "forward_headers", detail="转发头齐全"))

    https = fixture.get("https")
    if not isinstance(https, dict):
        checks.append(check("fail", "https", detail="缺少 https 对象；无法确认 HTTPS 与重定向"))
    else:
        enabled = https.get("enabled")
        redirect = https.get("redirect_http_to_https")
        if enabled is not True:
            checks.append(check("fail", "https_enabled", detail="https.enabled 不是 true"))
        else:
            checks.append(check("pass", "https_enabled", detail="HTTPS 已启用"))
        if redirect is not True:
            detail = "redirect_http_to_https 不是 true；HTTP 与 HTTPS 并存易留明文入口"
            checks.append(check("fail", "https_redirect", detail=detail))
        else:
            checks.append(check("pass", "https_redirect", detail="HTTP 重定向到 HTTPS 已开启"))
        cert_path = https.get("cert_path")
        if not isinstance(cert_path, str) or not cert_path.strip():
            checks.append(check("fail", "cert_path", detail="缺少证书路径；证书加载失败会让代理起不来或握手失败"))
        elif cert_path in placeholders:
            checks.append(check("fail", "cert_path", detail=f"cert_path={cert_path!r} 是占位值"))
        else:
            checks.append(check("pass", "cert_path", detail=f"cert_path={cert_path}"))

    renewal = fixture.get("renewal")
    if not isinstance(renewal, dict):
        checks.append(skipped("renewal", "夹具未提供 renewal 续期检查项，无法判断证书续期；缺字段不等于通过"))
    else:
        method = renewal.get("method")
        auto_renew = renewal.get("auto_renew")
        if not isinstance(method, str) or not method.strip() or method in placeholders:
            checks.append(check("fail", "renewal_method", detail="续期方式缺失或为占位值"))
        else:
            checks.append(check("pass", "renewal_method", detail=f"method={method}"))
        if auto_renew is not True:
            checks.append(check("fail", "renewal_auto", detail="auto_renew 不是 true；证书过期会直接导致 HTTPS 失败"))
        else:
            checks.append(check("pass", "renewal_auto", detail="自动续期已开启"))

    exposed = fixture.get("exposed_ports")
    if not isinstance(exposed, list) or not exposed:
        checks.append(check("fail", "exposed_ports", detail="缺少 exposed_ports 列表（防火墙/安全组放行端口）"))
    else:
        extra = [p for p in exposed if p not in allowed_ports]
        if extra:
            checks.append(
                check(
                    "fail",
                    "exposed_ports",
                    detail=f"对公网放行了多余端口 {extra}（只允许 {allowed_ports}）；应用端口不应直接暴露",
                )
            )
        else:
            checks.append(check("pass", "exposed_ports", detail=f"exposed_ports={exposed}"))

    exposed_directly = fixture.get("upstream_exposed_publicly")
    if exposed_directly is None:
        checks.append(skipped("upstream_exposed_publicly", "夹具未声明 upstream_exposed_publicly，跳过该项"))
    elif exposed_directly is True:
        checks.append(check("fail", "upstream_exposed_publicly", detail="应用端口对公网直接暴露；应只经反向代理进入"))
    else:
        checks.append(check("pass", "upstream_exposed_publicly", detail="应用端口未直接暴露"))

    health_path = fixture.get("health_check_path")
    if health_path is None:
        checks.append(skipped("health_check_path", "夹具未声明代理侧健康检查路径"))
    elif health_path != rules["expected_health_path"]:
        detail = f"期望 {rules['expected_health_path']}，实际 {health_path!r}"
        checks.append(check("fail", "health_check_path", detail=detail))
    else:
        checks.append(check("pass", "health_check_path", detail=f"path={health_path}"))

    if checks and all(item["status"] == "skip" for item in checks):
        # 全 skip 时不把缺失当通过；直接报错说明夹具没有可判定项。
        raise CheckError("反向代理夹具没有任何可判定项，检查无法进行")
    return report("proxy", proxy_path, checks)
