"""A9 本地 CORS 配置校验与响应头生成（教学 demo，不改 A5）。

口径：允许来源必须显式列出，不允许用 `*` 搭配凭据；响应回显请求的 `Origin`
并带 `Vary: Origin`，避免缓存把 A 源的响应发给 B 源。CORS 只管浏览器能不能读响应，
不是鉴权。
"""

from __future__ import annotations

from typing import Any

WILDCARD = "*"


class CorsConfigError(ValueError):
    """CORS 配置缺失、类型不对或使用了不安全的通配符。"""


def _is_http_origin(value: Any) -> bool:
    return isinstance(value, str) and (value.startswith("http://") or value.startswith("https://"))


def validate_cors_config(cfg: Any) -> None:
    """校验 CORS 配置；不合法直接抛 CorsConfigError，mock 服务拒绝启动。"""
    if not isinstance(cfg, dict):
        raise CorsConfigError("CORS 配置必须是 JSON 对象")
    origins = cfg.get("allow_origins")
    if not isinstance(origins, list) or not origins:
        raise CorsConfigError("allow_origins 必须是非空列表")
    credentials = cfg.get("allow_credentials")
    if not isinstance(credentials, bool):
        raise CorsConfigError("allow_credentials 必须是布尔值")
    has_wildcard = any(
        isinstance(origin, str) and (origin == WILDCARD or origin.endswith("*"))
        for origin in origins
    )
    if has_wildcard and credentials:
        raise CorsConfigError("允许凭据时 allow_origins 不能包含 * 或通配符")
    if has_wildcard:
        raise CorsConfigError("allow_origins 不能使用 * 或通配符；请显式列出允许来源")
    for origin in origins:
        if not _is_http_origin(origin):
            raise CorsConfigError("allow_origins 的每一项都必须是 http(s):// 开头的来源")
        if origin.endswith("/"):
            raise CorsConfigError("allow_origins 不要带结尾斜杠")
    methods = cfg.get("allow_methods")
    if not isinstance(methods, list) or not methods:
        raise CorsConfigError("allow_methods 必须是非空列表")
    if any(not isinstance(m, str) or m not in ("GET", "POST", "OPTIONS") for m in methods):
        raise CorsConfigError("allow_methods 只允许 GET、POST、OPTIONS")
    headers = cfg.get("allow_headers")
    if not isinstance(headers, list) or any(not isinstance(h, str) or not h for h in headers):
        raise CorsConfigError("allow_headers 必须是非空字符串列表")
    expose = cfg.get("expose_headers", [])
    if not isinstance(expose, list) or any(not isinstance(h, str) or not h for h in expose):
        raise CorsConfigError("expose_headers 必须是字符串列表")
    max_age = cfg.get("max_age_seconds", 600)
    if not isinstance(max_age, int) or isinstance(max_age, bool) or max_age < 0:
        raise CorsConfigError("max_age_seconds 必须是非负整数")


def is_origin_allowed(origin: str | None, cfg: dict[str, Any]) -> bool:
    """精确匹配来源；缺 Origin 或不在显式白名单里都视为不允许。"""
    return bool(origin) and origin in cfg["allow_origins"]


def preflight_headers(
    origin: str | None,
    request_method: str | None,
    request_headers: str | None,
    cfg: dict[str, Any],
) -> dict[str, str] | None:
    """生成预检响应头；来源或方法不允许时返回 None。"""
    if not is_origin_allowed(origin, cfg) or not origin:
        return None
    if not request_method or request_method.upper() not in cfg["allow_methods"]:
        return None
    allowed_headers = {h.lower() for h in cfg["allow_headers"]}
    requested = [part.strip() for part in (request_headers or "").split(",") if part.strip()]
    if any(part.lower() not in allowed_headers for part in requested):
        return None
    headers = {
        "Access-Control-Allow-Origin": origin,
        "Vary": "Origin",
        "Access-Control-Allow-Methods": ", ".join(cfg["allow_methods"]),
        "Access-Control-Allow-Headers": ", ".join(cfg["allow_headers"]),
        "Access-Control-Max-Age": str(cfg.get("max_age_seconds", 600)),
    }
    if cfg["allow_credentials"]:
        headers["Access-Control-Allow-Credentials"] = "true"
    return headers


def actual_headers(origin: str | None, cfg: dict[str, Any]) -> dict[str, str]:
    """生成实际响应头：允许来源回显 Origin；拒绝来源不发 ACAO；始终带 Vary: Origin。"""
    if not is_origin_allowed(origin, cfg) or not origin:
        return {"Vary": "Origin"}
    headers = {
        "Access-Control-Allow-Origin": origin,
        "Vary": "Origin",
    }
    if cfg["allow_credentials"]:
        headers["Access-Control-Allow-Credentials"] = "true"
    expose = cfg.get("expose_headers", [])
    if expose:
        headers["Access-Control-Expose-Headers"] = ", ".join(expose)
    return headers
