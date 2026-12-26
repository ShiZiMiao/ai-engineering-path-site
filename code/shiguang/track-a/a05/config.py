"""A5 配置读取：config.json 与环境变量（可选的本地 .env 只补空缺）。

config.json 只放合成账号的 PBKDF2 哈希、角色权限、限流配额与任务/回调演示配置；
认证签名密钥（SHIGUANG_AUTH_SECRET）与 Webhook 签名密钥（SHIGUANG_WEBHOOK_SECRET）
从环境变量读取；本机也可复制 .env.example 为 .env，由 load_env_file 补进环境变量，
已有终端变量优先，缺失时 create_app 启动失败。
"""

from __future__ import annotations

import json
import os
import time
from collections.abc import MutableMapping
from pathlib import Path
from typing import Any

CONFIG_PATH = Path(__file__).with_name("config.json")
ENV_PATH = Path(__file__).with_name(".env")
AUTH_SECRET_ENV = "SHIGUANG_AUTH_SECRET"
WEBHOOK_SECRET_ENV = "SHIGUANG_WEBHOOK_SECRET"

REQUIRED_KEYS = (
    "pbkdf2_iterations",
    "jwt_ttl_seconds",
    "session_ttl_seconds",
    "job_max_attempts",
    "job_backoff_seconds",
    "sse_poll_interval_seconds",
    "sse_timeout_seconds",
    "webhook_max_attempts",
    "webhook_backoff_seconds",
    "webhook_tolerance_seconds",
    "webhook_timeout_seconds",
    "accounts",
    "roles",
    "rate_limits",
)


class ConfigError(ValueError):
    """配置缺失或非法时抛出；create_app 会中止启动。"""


class Clock:
    """可注入时钟：默认跟随系统时间；测试可传 start 固定并 advance。"""

    def __init__(self, start: float | None = None) -> None:
        self._fixed = None if start is None else float(start)

    def now(self) -> float:
        if self._fixed is None:
            return time.time()
        return self._fixed

    def advance(self, seconds: float) -> None:
        if self._fixed is None:
            raise RuntimeError("系统时钟不支持 advance；请用 Clock(start=...) 构造固定时钟")
        self._fixed += float(seconds)


def _validate_rate_limits(rate_limits: Any) -> None:
    if not isinstance(rate_limits, dict) or "default" not in rate_limits:
        raise ConfigError("配置 rate_limits 必须包含 default")
    for route, spec in rate_limits.items():
        if not isinstance(spec, dict):
            raise ConfigError(f"rate_limits[{route}] 必须是对象")
        limit = spec.get("limit")
        window = spec.get("window_seconds")
        if (
            not isinstance(limit, int)
            or isinstance(limit, bool)
            or limit <= 0
            or not isinstance(window, int)
            or isinstance(window, bool)
            or window <= 0
        ):
            raise ConfigError(f"rate_limits[{route}] 的 limit 与 window_seconds 必须是正整数")


def validate_config(raw: Any) -> dict[str, Any]:
    if not isinstance(raw, dict):
        raise ConfigError("配置文件顶层必须是对象")
    missing = [key for key in REQUIRED_KEYS if key not in raw]
    if missing:
        raise ConfigError(f"配置缺少字段：{', '.join(missing)}")
    if not isinstance(raw["accounts"], list) or not raw["accounts"]:
        raise ConfigError("配置 accounts 必须是非空列表")
    for account in raw["accounts"]:
        if not isinstance(account, dict):
            raise ConfigError("accounts 的每一项必须是对象")
        for key in ("username", "role", "tenant_id", "salt", "password_hash"):
            if not isinstance(account.get(key), str) or not account[key]:
                raise ConfigError(f"账号缺少字段 {key}")
    if not isinstance(raw["roles"], dict) or not raw["roles"]:
        raise ConfigError("配置 roles 必须是非空对象")
    _validate_rate_limits(raw["rate_limits"])
    return raw


def load_config(path: Path | None = None) -> dict[str, Any]:
    config_path = path if path is not None else CONFIG_PATH
    try:
        raw = json.loads(config_path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ConfigError(f"找不到配置文件：{config_path}") from exc
    except json.JSONDecodeError as exc:
        raise ConfigError(f"配置文件不是合法 JSON：{exc}") from exc
    return validate_config(raw)


def load_env_file(
    path: Path | None = None, environ: MutableMapping[str, str] | None = None
) -> dict[str, str]:
    """把本地 .env 中的 KEY=VALUE 补进环境变量；不覆盖已有环境变量。

    `.env` 是可选的本地便捷入口；签名密钥仍然从环境变量（os.environ）读取。
    测试可传独立的 environ 字典，避免污染进程环境。
    """
    env_path = path if path is not None else ENV_PATH
    target = os.environ if environ is None else environ
    loaded: dict[str, str] = {}
    if not env_path.exists():
        return loaded
    try:
        lines = env_path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return loaded
    for raw_line in lines:
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export ") :].strip()
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if not key:
            continue
        loaded[key] = value
        if not target.get(key, "").strip():
            target[key] = value
    return loaded


def resolve_secrets() -> tuple[str, str]:
    """认证签名密钥与 Webhook 签名密钥只从环境变量读取。"""
    missing: list[str] = []
    auth_value = os.environ.get(AUTH_SECRET_ENV, "").strip()
    webhook_value = os.environ.get(WEBHOOK_SECRET_ENV, "").strip()
    if not auth_value:
        missing.append(AUTH_SECRET_ENV)
    if not webhook_value:
        missing.append(WEBHOOK_SECRET_ENV)
    if missing:
        raise ConfigError(
            f"缺少环境变量：{', '.join(missing)}；签名密钥只从环境变量读取"
            "（变量名参见 .env.example，不要把 .env 或真实密钥提交进仓库）"
        )
    return auth_value, webhook_value
