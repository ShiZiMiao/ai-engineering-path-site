from __future__ import annotations

from chat_client import chat
from prompts import build_messages


def test_chat_returns_json_reply(base_url: str) -> None:
    result = chat(build_messages("SP001 还在吗？"))
    assert "SP001" in result.text
    assert result.raw["choices"][0]["message"]["role"] == "assistant"
    assert result.prompt_tokens > 0
    assert result.completion_tokens > 0
