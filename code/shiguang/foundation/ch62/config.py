"""第 26 章配置：端点、流式、重试与日志级别。

`.env` 是教学用的最小格式：一行一个 KEY=VALUE，忽略空行与 # 注释。
环境变量优先于 `.env`；`validate()` 在应用启动时把配置问题一次性列出来。
"""

from __future__ import annotations

import os
from pathlib import Path
from urllib.parse import urlparse

DEFAULT_BASE = "http://127.0.0.1:8768"
DEFAULT_MODEL = "teaching-chat"
DEFAULT_TIMEOUT = "10"
DEFAULT_MAX_OUTPUT_TOKENS = "256"
DEFAULT_RETRY_MAX = "2"
DEFAULT_RETRY_BASE = "0.5"
DEFAULT_STREAM = "1"
DEFAULT_LOG_LEVEL = "INFO"
ENV_PATH = Path(__file__).with_name(".env")

LOG_LEVELS = {"DEBUG", "INFO", "WARNING", "ERROR"}


def load_env_file(path: str | Path | None = None) -> None:
    env_path = Path(path) if path is not None else ENV_PATH
    if not env_path.exists():
        return
    for raw in env_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        # 空值视为未设置：某些运行环境会把密钥注入成空串，空串不应挡住 .env
        if key and not os.environ.get(key):
            os.environ[key] = value


def chat_base() -> str:
    """到主机/端口为止，不带 /v1；客户端会拼 /v1/chat/completions。"""
    return os.environ.get("SHIGUANG_CHAT_BASE", DEFAULT_BASE).rstrip("/")


def chat_model() -> str:
    return os.environ.get("SHIGUANG_CHAT_MODEL", DEFAULT_MODEL)


def chat_key() -> str:
    return os.environ.get("SHIGUANG_CHAT_API_KEY", "")


def timeout_s() -> float:
    return float(os.environ.get("SHIGUANG_CHAT_TIMEOUT", DEFAULT_TIMEOUT))


def max_output_tokens() -> int:
    return int(os.environ.get("SHIGUANG_MAX_OUTPUT_TOKENS", DEFAULT_MAX_OUTPUT_TOKENS))


def retry_max() -> int:
    """允许的重试次数；0 表示只发一次，不重试。"""
    return int(os.environ.get("SHIGUANG_RETRY_MAX", DEFAULT_RETRY_MAX))


def retry_base_s() -> float:
    return float(os.environ.get("SHIGUANG_RETRY_BASE", DEFAULT_RETRY_BASE))


def stream_enabled() -> bool:
    return os.environ.get("SHIGUANG_STREAM", DEFAULT_STREAM).strip() == "1"


def log_level() -> str:
    return os.environ.get("SHIGUANG_LOG_LEVEL", DEFAULT_LOG_LEVEL).strip().upper()


def _parse_int(name: str, default: str) -> int | None:
    try:
        return int(os.environ.get(name, default).strip())
    except (TypeError, ValueError):
        return None


def _parse_float(name: str, default: str) -> float | None:
    try:
        return float(os.environ.get(name, default).strip())
    except (TypeError, ValueError):
        return None


def validate() -> list[str]:
    """返回所有配置问题；空列表表示可以启动。"""
    problems: list[str] = []
    base = chat_base()
    parsed = urlparse(base)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        problems.append("SHIGUANG_CHAT_BASE 必须是 http:// 或 https:// 开头的地址")
    if base.endswith("/v1"):
        problems.append("SHIGUANG_CHAT_BASE 不要以 /v1 结尾；客户端会自己拼 /v1/chat/completions")
    if parsed.username or parsed.password:
        problems.append("SHIGUANG_CHAT_BASE 不要带账号密码；密钥只放 SHIGUANG_CHAT_API_KEY")

    if not chat_model().strip():
        problems.append("SHIGUANG_CHAT_MODEL 不能为空")

    timeout = _parse_float("SHIGUANG_CHAT_TIMEOUT", DEFAULT_TIMEOUT)
    if timeout is None or timeout <= 0:
        problems.append("SHIGUANG_CHAT_TIMEOUT 必须是大于 0 的秒数")

    max_tokens = _parse_int("SHIGUANG_MAX_OUTPUT_TOKENS", DEFAULT_MAX_OUTPUT_TOKENS)
    if max_tokens is None or max_tokens <= 0:
        problems.append("SHIGUANG_MAX_OUTPUT_TOKENS 必须是大于 0 的整数")

    retry_max_value = _parse_int("SHIGUANG_RETRY_MAX", DEFAULT_RETRY_MAX)
    if retry_max_value is None or retry_max_value < 0:
        problems.append("SHIGUANG_RETRY_MAX 必须是 0 或正整数（0 表示不重试）")

    retry_base_value = _parse_float("SHIGUANG_RETRY_BASE", DEFAULT_RETRY_BASE)
    if retry_base_value is None or retry_base_value < 0:
        problems.append("SHIGUANG_RETRY_BASE 必须是非负秒数")

    stream_value = os.environ.get("SHIGUANG_STREAM", DEFAULT_STREAM).strip()
    if stream_value not in ("0", "1"):
        problems.append("SHIGUANG_STREAM 只接受 0 或 1")

    if log_level() not in LOG_LEVELS:
        problems.append("SHIGUANG_LOG_LEVEL 只接受 DEBUG/INFO/WARNING/ERROR")

    return problems
