from __future__ import annotations

import os
from pathlib import Path

import pytest

import config

KEYS = (
    "SHIGUANG_CHAT_BASE",
    "SHIGUANG_CHAT_MODEL",
    "SHIGUANG_CHAT_API_KEY",
    "SHIGUANG_CHAT_TIMEOUT",
    "SHIGUANG_MAX_OUTPUT_TOKENS",
)


def _clear_env() -> None:
    for key in KEYS:
        os.environ.pop(key, None)


@pytest.fixture(autouse=True)
def preserve_env():
    old = {key: os.environ.get(key) for key in KEYS}
    _clear_env()
    yield
    for key, value in old.items():
        if value is None:
            os.environ.pop(key, None)
        else:
            os.environ[key] = value


def test_defaults() -> None:
    _clear_env()
    assert config.chat_base() == "http://127.0.0.1:8767"
    assert config.chat_model() == "teaching-chat"
    assert config.chat_key() == ""
    assert config.timeout_s() == 10.0
    assert config.max_output_tokens() == 256


def test_env_file_loads(tmp_path: Path) -> None:
    _clear_env()
    env_file = tmp_path / ".env"
    env_file.write_text(
        "SHIGUANG_CHAT_BASE=http://127.0.0.1:9999\n"
        "SHIGUANG_CHAT_MODEL=teaching-test\n"
        "SHIGUANG_CHAT_TIMEOUT=60\n",
        encoding="utf-8",
    )
    try:
        config.load_env_file(env_file)
        assert config.chat_base() == "http://127.0.0.1:9999"
        assert config.chat_model() == "teaching-test"
        assert config.timeout_s() == 60.0
    finally:
        _clear_env()


def test_env_var_beats_env_file(tmp_path: Path, monkeypatch) -> None:
    _clear_env()
    env_file = tmp_path / ".env"
    env_file.write_text("SHIGUANG_CHAT_MODEL=from-file\n", encoding="utf-8")
    monkeypatch.setenv("SHIGUANG_CHAT_MODEL", "from-env")
    try:
        config.load_env_file(env_file)
        assert config.chat_model() == "from-env"
    finally:
        _clear_env()
