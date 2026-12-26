from __future__ import annotations

import pytest

from chat_client import ChatError, chat


def test_chat_returns_text_and_usage(base_url: str) -> None:
    messages = [
        {"role": "system", "content": "你是拾光集市的客服助手。"},
        {"role": "user", "content": "SP001 还在吗？"},
    ]
    result = chat(messages)
    assert "SP001" in result.text
    assert "成色" in result.text
    assert result.prompt_tokens > 0
    assert result.completion_tokens > 0


def test_chat_connection_error(monkeypatch) -> None:
    monkeypatch.setenv("SHIGUANG_CHAT_BASE", "http://127.0.0.1:9")
    monkeypatch.setenv("SHIGUANG_CHAT_TIMEOUT", "1")
    with pytest.raises(ChatError) as excinfo:
        chat([{"role": "user", "content": "SP001 还在吗？"}])
    assert excinfo.value.status == 0
    assert excinfo.value.code == "connection_error"
    assert excinfo.value.retryable is True
