"""第 24 章配置：教学对话服务的 base URL、模型名与预算参数。

`.env` 是教学用的最小格式：一行一个 KEY=VALUE，忽略空行与 # 注释。
环境变量优先于 `.env`，测试可以用 monkeypatch 注入，不依赖本机文件。
"""

from __future__ import annotations

import os
from pathlib import Path

DEFAULT_BASE = "http://127.0.0.1:8766"
DEFAULT_MODEL = "teaching-stub"
ENV_PATH = Path(__file__).with_name(".env")


def load_env_file(path: str | Path = ENV_PATH) -> None:
    env_path = Path(path)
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
    return os.environ.get("SHIGUANG_CHAT_BASE", DEFAULT_BASE).rstrip("/")


def chat_model() -> str:
    return os.environ.get("SHIGUANG_CHAT_MODEL", DEFAULT_MODEL)


def chat_key() -> str:
    return os.environ.get("SHIGUANG_CHAT_API_KEY", "")


def timeout_s() -> float:
    return float(os.environ.get("SHIGUANG_CHAT_TIMEOUT", "10"))


def context_tokens() -> int:
    return int(os.environ.get("SHIGUANG_CONTEXT_TOKENS", "4096"))


def max_output_tokens() -> int:
    return int(os.environ.get("SHIGUANG_MAX_OUTPUT_TOKENS", "256"))
