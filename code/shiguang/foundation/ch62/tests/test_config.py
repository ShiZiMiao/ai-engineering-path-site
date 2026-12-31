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
    "SHIGUANG_RETRY_MAX",
    "SHIGUANG_RETRY_BASE",
    "SHIGUANG_STREAM",
    "SHIGUANG_LOG_LEVEL",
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


def _set_valid() -> None:
    os.environ["SHIGUANG_CHAT_BASE"] = "http://127.0.0.1:8768"
    os.environ["SHIGUANG_CHAT_MODEL"] = "teaching-chat"
    os.environ["SHIGUANG_CHAT_TIMEOUT"] = "10"
    os.environ["SHIGUANG_MAX_OUTPUT_TOKENS"] = "256"
    os.environ["SHIGUANG_RETRY_MAX"] = "2"
    os.environ["SHIGUANG_RETRY_BASE"] = "0.5"
    os.environ["SHIGUANG_STREAM"] = "1"
    os.environ["SHIGUANG_LOG_LEVEL"] = "INFO"


def test_defaults() -> None:
    _clear_env()
    assert config.chat_base() == "http://127.0.0.1:8768"
    assert config.chat_model() == "teaching-chat"
    assert config.chat_key() == ""
    assert config.timeout_s() == 10.0
    assert config.max_output_tokens() == 256
    assert config.retry_max() == 2
    assert config.retry_base_s() == 0.5
    assert config.stream_enabled() is True
    assert config.log_level() == "INFO"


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


def test_validate_accepts_valid_config() -> None:
    _set_valid()
    assert config.validate() == []


def test_validate_accepts_retry_zero() -> None:
    _set_valid()
    os.environ["SHIGUANG_RETRY_MAX"] = "0"
    assert config.validate() == []
    assert config.retry_max() == 0


def test_validate_rejects_v1_suffix() -> None:
    _set_valid()
    os.environ["SHIGUANG_CHAT_BASE"] = "http://127.0.0.1:8768/v1"
    problems = config.validate()
    assert any("/v1" in problem for problem in problems)


def test_validate_rejects_credentials() -> None:
    _set_valid()
    os.environ["SHIGUANG_CHAT_BASE"] = "http://user:pass@127.0.0.1:8768"
    problems = config.validate()
    assert any("账号密码" in problem for problem in problems)


def test_validate_rejects_bad_numbers_and_enums() -> None:
    _set_valid()
    os.environ["SHIGUANG_CHAT_TIMEOUT"] = "0"
    os.environ["SHIGUANG_MAX_OUTPUT_TOKENS"] = "0"
    os.environ["SHIGUANG_RETRY_MAX"] = "-1"
    os.environ["SHIGUANG_RETRY_BASE"] = "-0.1"
    os.environ["SHIGUANG_STREAM"] = "2"
    os.environ["SHIGUANG_LOG_LEVEL"] = "TRACE"
    problems = config.validate()
    assert len(problems) == 6
    assert any("TIMEOUT" in problem for problem in problems)
    assert any("MAX_OUTPUT_TOKENS" in problem for problem in problems)
    assert any("RETRY_MAX" in problem for problem in problems)
    assert any("RETRY_BASE" in problem for problem in problems)
    assert any("STREAM" in problem for problem in problems)
    assert any("LOG_LEVEL" in problem for problem in problems)
