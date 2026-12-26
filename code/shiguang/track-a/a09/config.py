"""A9 mock 配置与环境变量（教学 demo，不读也不改 A5 配置）。

口径：
- `A09_MOCK_AUTH_TOKEN` 必需；缺失或空白时抛 ConfigError，mock 服务拒绝启动；
- `A09_MOCK_HOST` 只允许回环地址（127.0.0.1 / localhost；不提供 IPv6 地址，ThreadingHTTPServer 默认按 IPv4 绑定）；
- `A09_MOCK_PORT` 为 1-65535 的整数，默认 8771；
- 本机 `.env` 只补空缺、不覆盖终端已有的环境变量；`.env` 不入库，仓库只留 `.env.example` 占位；
- 加载 `fixtures/cors_config.json` 并校验（委托 cors.validate_cors_config），不合法同样拒绝启动。
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

from cors import CorsConfigError, validate_cors_config

BASE_DIR = Path(__file__).resolve().parent
FIXTURES_DIR = BASE_DIR / "fixtures"
ENV_PATH = BASE_DIR / ".env"
CORS_CONFIG_PATH = FIXTURES_DIR / "cors_config.json"

AUTH_TOKEN_ENV = "A09_MOCK_AUTH_TOKEN"
HOST_ENV = "A09_MOCK_HOST"
PORT_ENV = "A09_MOCK_PORT"

ALLOWED_HOSTS = ("127.0.0.1", "localhost")
DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8771


class ConfigError(ValueError):
    """配置缺失或非法时抛出；mock 服务启动前中止。"""


@dataclass(frozen=True)
class Settings:
    auth_token: str
    host: str
    port: int
    cors: dict[str, Any]


def load_env_file(path: Path | None = None, env: dict[str, str] | None = None) -> list[str]:
    """读取简单的 KEY=VALUE 行，只补空缺、不覆盖已存在的变量（不打印值）。"""
    target = ENV_PATH if path is None else path
    store = os.environ if env is None else env
    filled: list[str] = []
    if not target.is_file():
        return filled
    for raw_line in target.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip()
        if not key or key in store:
            continue
        store[key] = value
        filled.append(key)
    return filled


def load_cors_config(path: Path | None = None) -> dict[str, Any]:
    target = CORS_CONFIG_PATH if path is None else path
    try:
        cfg = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ConfigError(f"无法读取 CORS 配置：{target.name}") from exc
    try:
        validate_cors_config(cfg)
    except CorsConfigError as exc:
        raise ConfigError(f"CORS 配置不合法：{exc}") from exc
    return cfg


def build_settings(env: Mapping[str, str] | None = None) -> Settings:
    """从环境变量构造并校验配置；任何缺失/非法都抛 ConfigError。"""
    store: Mapping[str, str] = os.environ if env is None else env
    token = (store.get(AUTH_TOKEN_ENV) or "").strip()
    if not token:
        raise ConfigError(
            f"缺少环境变量 {AUTH_TOKEN_ENV}；请先设置本地占位令牌"
            "（见 .env.example，可复制为 .env 或直接在终端设置）"
        )
    host = (store.get(HOST_ENV) or DEFAULT_HOST).strip()
    if host not in ALLOWED_HOSTS:
        raise ConfigError(f"{HOST_ENV} 只允许回环地址 {', '.join(ALLOWED_HOSTS)}")
    raw_port = (store.get(PORT_ENV) or str(DEFAULT_PORT)).strip()
    try:
        port = int(raw_port)
    except ValueError as exc:
        raise ConfigError(f"{PORT_ENV} 必须是整数") from exc
    if not 1 <= port <= 65535:
        raise ConfigError(f"{PORT_ENV} 必须在 1-65535 之间")
    return Settings(auth_token=token, host=host, port=port, cors=load_cors_config())
