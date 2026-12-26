"""A6 配置：a06 本地静态服务与 A5 同源代理（只绑定回环，无密钥）。

运行时只用 Python 标准库；A5 的环境变量与合成账号不复制到 a06。
"""

from __future__ import annotations

import dataclasses
from urllib.parse import urlsplit

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8770
DEFAULT_API_BASE = "http://127.0.0.1:8769"
DEFAULT_STREAM_DELAY_MS = 300
LOOPBACK_HOSTS = ("127.0.0.1", "localhost")


class ConfigError(ValueError):
    """本地配置错误（端口、回环地址、延迟参数非法等）。"""


@dataclasses.dataclass(frozen=True)
class Settings:
    """a06 本地服务配置（仅本机回环；不含密钥）。"""

    static_dir: str
    port: int = DEFAULT_PORT
    api_host: str = "localhost"
    api_port: int = 8769
    proxy_delay_ms: int = 0
    stream_delay_ms: int = DEFAULT_STREAM_DELAY_MS


def validate_port(port: int) -> int:
    value = int(port)
    if not 0 <= value <= 65535:
        raise ConfigError(f"端口必须在 0–65535 之间：{port}")
    return value


def validate_api_base(value: str) -> tuple[str, int]:
    """只接受 http://127.0.0.1:<port> 或 http://localhost:<port> 的回环地址。"""
    raw = str(value).strip()
    parsed = urlsplit(raw)
    if parsed.scheme != "http":
        raise ConfigError("A06_API_BASE 只接受 http://127.0.0.1:<port> 或 http://localhost:<port>")
    if parsed.hostname not in LOOPBACK_HOSTS:
        raise ConfigError("A06_API_BASE 只允许本机回环地址（127.0.0.1 / localhost），拒绝外部主机")
    if parsed.username is not None or parsed.password is not None:
        raise ConfigError("A06_API_BASE 不允许包含用户信息")
    try:
        port = parsed.port
    except ValueError as exc:
        raise ConfigError(f"A06_API_BASE 端口无效：{raw}") from exc
    if port is None:
        raise ConfigError("A06_API_BASE 必须显式包含端口（如 http://127.0.0.1:8769）")
    if parsed.path not in ("", "/") or parsed.query or parsed.fragment:
        raise ConfigError("A06_API_BASE 不能带路径、查询串或片段")
    host = "127.0.0.1" if parsed.hostname == "localhost" else str(parsed.hostname)
    return host, port


def build_settings(
    *,
    static_dir: str,
    port: int = DEFAULT_PORT,
    api_base: str = DEFAULT_API_BASE,
    demo_delay_ms: int | None = None,
) -> Settings:
    """组装配置。demo_delay_ms 为 None 时：代理延迟 0，演示流式块间延迟用默认 300ms。"""
    host, api_port = validate_api_base(api_base)
    if demo_delay_ms is not None and int(demo_delay_ms) < 0:
        raise ConfigError("--demo-delay-ms 不能为负数")
    if demo_delay_ms is None:
        proxy_delay_ms = 0
        stream_delay_ms = DEFAULT_STREAM_DELAY_MS
    else:
        proxy_delay_ms = int(demo_delay_ms)
        stream_delay_ms = int(demo_delay_ms)
    return Settings(
        static_dir=str(static_dir),
        port=validate_port(port),
        api_host=host,
        api_port=api_port,
        proxy_delay_ms=proxy_delay_ms,
        stream_delay_ms=stream_delay_ms,
    )
