from __future__ import annotations

import os

import pytest

from demo_server import serve

ENV_KEYS = (
    "SHIGUANG_CHAT_BASE",
    "SHIGUANG_CHAT_MODEL",
    "SHIGUANG_CHAT_API_KEY",
    "SHIGUANG_CHAT_TIMEOUT",
    "SHIGUANG_MAX_OUTPUT_TOKENS",
    "SHIGUANG_RETRY_MAX",
    "SHIGUANG_RETRY_BASE",
    "SHIGUANG_STREAM",
    "SHIGUANG_LOG_LEVEL",
)


@pytest.fixture()
def base_url() -> str:
    old = {key: os.environ.get(key) for key in ENV_KEYS}
    with serve(port=0) as url:
        os.environ["SHIGUANG_CHAT_BASE"] = url
        os.environ["SHIGUANG_CHAT_TIMEOUT"] = "2"
        os.environ["SHIGUANG_RETRY_MAX"] = "2"
        os.environ["SHIGUANG_RETRY_BASE"] = "0"
        os.environ["SHIGUANG_STREAM"] = "1"
        os.environ["SHIGUANG_LOG_LEVEL"] = "INFO"
        try:
            yield url
        finally:
            for key, value in old.items():
                if value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = value
