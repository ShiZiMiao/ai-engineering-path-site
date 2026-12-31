"""读取第 23 章的配置：base URL 与本地演示密钥。

`.env` 是教学用的最小格式：一行一个 KEY=VALUE，忽略空行与 # 注释。
环境变量优先于 `.env`，这样测试可以用 monkeypatch 注入，不依赖本机文件。
真实项目用 python-dotenv 等工具；这里 10 行够用，也看得见它做了什么。
"""

from __future__ import annotations

import os
from pathlib import Path

DEFAULT_BASE = "http://127.0.0.1:8765"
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


def api_base() -> str:
    return os.environ.get("SHIGUANG_API_BASE", DEFAULT_BASE).rstrip("/")


def api_key() -> str:
    return os.environ.get("SHIGUANG_API_KEY", "")
