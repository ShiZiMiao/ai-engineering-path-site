from __future__ import annotations

from errors import ChatError, user_hint


def test_user_hint_for_auth() -> None:
    assert "密钥" in user_hint(ChatError(401, "auth", "bad key"))


def test_user_hint_for_rate_limit() -> None:
    assert "限流" in user_hint(ChatError(429, "rate_limited", "slow down"))


def test_user_hint_for_stream_cut() -> None:
    assert "不完整" in user_hint(ChatError(200, "stream_cut", "cut"))


def test_user_hint_for_truncated_mentions_max_tokens() -> None:
    hint = user_hint(ChatError(200, "truncated", "length"))
    assert "SHIGUANG_MAX_OUTPUT_TOKENS" in hint


def test_user_hint_falls_back_to_code() -> None:
    hint = user_hint(ChatError(418, "teapot", "short and stout"))
    assert "teapot" in hint
