from __future__ import annotations

import logging
import random

import pytest
import requests

import chat_client
from chat_client import _backoff_s, chat, chat_stream
from demo_server import serve
from errors import ChatError
from logging_setup import JsonFormatter


class _FakeStreamResponse:
    def __init__(self, lines: list[str], error: Exception | None = None):
        self.status_code = 200
        self.headers = {"Content-Type": "text/event-stream; charset=utf-8"}
        self._lines = lines
        self._error = error

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def iter_lines(self, decode_unicode: bool = True):
        for line in self._lines:
            yield line
        if self._error is not None:
            raise self._error


def _use_server(monkeypatch, url: str, **overrides: str) -> None:
    monkeypatch.setenv("SHIGUANG_CHAT_BASE", url)
    monkeypatch.setenv("SHIGUANG_CHAT_MODEL", "teaching-chat")
    monkeypatch.setenv("SHIGUANG_CHAT_TIMEOUT", "2")
    monkeypatch.setenv("SHIGUANG_RETRY_MAX", "2")
    monkeypatch.setenv("SHIGUANG_RETRY_BASE", "0")
    monkeypatch.setenv("SHIGUANG_STREAM", "1")
    for key, value in overrides.items():
        monkeypatch.setenv(key, value)


def _messages() -> list[dict[str, str]]:
    return [{"role": "user", "content": "SP001 还在吗？"}]


def test_backoff_is_reproducible_with_seed() -> None:
    first = _backoff_s(2, 0.5, None, random.Random(7))
    second = _backoff_s(2, 0.5, None, random.Random(7))
    assert first == second
    assert 0.0 <= first <= 1.0


def test_chat_non_stream(base_url: str) -> None:
    result = chat(_messages())
    assert "SP001" in result.text
    assert result.prompt_tokens > 0
    assert result.completion_tokens > 0


def test_chat_stream_complete(base_url: str) -> None:
    deltas = list(chat_stream(_messages()))
    text = "".join(deltas)
    assert "SP001" in text
    assert "300 元" in text


def test_stream_uses_utf8_when_server_omits_charset(monkeypatch) -> None:
    class _NoCharsetResponse(_FakeStreamResponse):
        def __init__(self, lines: list[str]):
            super().__init__(lines)
            self.headers = {"Content-Type": "text/event-stream"}
            self.encoding = "ISO-8859-1"

        def iter_lines(self, decode_unicode: bool = True):
            for line in self._lines:
                yield line.encode("utf-8").decode(self.encoding)

    _use_server(monkeypatch, "http://stub")
    lines = [
        'data: {"choices":[{"delta":{"content":"你好"}}]}',
        "",
        "data: [DONE]",
        "",
    ]
    fake = _NoCharsetResponse(lines)
    monkeypatch.setattr(chat_client.requests, "post", lambda *args, **kwargs: fake)
    assert "".join(chat_stream(_messages())) == "你好"


def test_not_sse_can_fall_back_to_non_stream(monkeypatch) -> None:
    with serve(port=0, fail_mode="not_sse", fail_times=0) as url:
        _use_server(monkeypatch, url)
        with pytest.raises(ChatError) as excinfo:
            list(chat_stream(_messages()))
        assert excinfo.value.code == "not_sse"
        assert excinfo.value.retryable is False
        result = chat(_messages())
        assert "SP001" in result.text


def test_401_is_not_retried(monkeypatch) -> None:
    retries: list[tuple[int, str, float]] = []
    sleeps: list[float] = []
    with serve(port=0, fail_mode="401", fail_times=0) as url:
        _use_server(monkeypatch, url)
        with pytest.raises(ChatError) as excinfo:
            list(
                chat_stream(
                    _messages(),
                    on_retry=lambda attempt, exc, wait: retries.append((attempt, exc.code, wait)),
                    sleep_fn=sleeps.append,
                )
            )
    assert excinfo.value.code == "auth"
    assert excinfo.value.retryable is False
    assert retries == []
    assert sleeps == []


def test_429_retries_then_succeeds(monkeypatch) -> None:
    retries: list[tuple[int, str, float]] = []
    sleeps: list[float] = []
    with serve(port=0, fail_mode="429", fail_times=2) as url:
        _use_server(monkeypatch, url)
        text = "".join(
            chat_stream(
                _messages(),
                on_retry=lambda attempt, exc, wait: retries.append((attempt, exc.code, wait)),
                sleep_fn=sleeps.append,
            )
        )
    assert "SP001" in text
    assert [attempt for attempt, _, _ in retries] == [1, 2]
    assert all(code == "rate_limited" for _, code, _ in retries)
    # 教学服务的 429 带 Retry-After: 1；客户端按它等待，但封顶 5 秒。
    assert sleeps == [1.0, 1.0]


def test_429_gives_up_when_retry_disabled(monkeypatch) -> None:
    sleeps: list[float] = []
    with serve(port=0, fail_mode="429", fail_times=0) as url:
        _use_server(monkeypatch, url, SHIGUANG_RETRY_MAX="0")
        with pytest.raises(ChatError) as excinfo:
            list(chat_stream(_messages(), sleep_fn=sleeps.append))
    assert excinfo.value.code == "rate_limited"
    assert excinfo.value.retryable is True
    assert sleeps == []


def test_500_retries_then_succeeds(monkeypatch) -> None:
    sleeps: list[float] = []
    expected = _backoff_s(1, 0.5, None, random.Random(7))
    with serve(port=0, fail_mode="500", fail_times=1) as url:
        _use_server(monkeypatch, url, SHIGUANG_RETRY_BASE="0.5")
        text = "".join(
            chat_stream(
                _messages(),
                rng=random.Random(7),
                sleep_fn=sleeps.append,
            )
        )
    assert "SP001" in text
    assert sleeps == [expected]


def test_stream_cut_after_text_is_not_retried(monkeypatch) -> None:
    received: list[str] = []
    retries: list[int] = []
    with serve(port=0, fail_mode="cut", fail_times=0) as url:
        _use_server(monkeypatch, url)
        with pytest.raises(ChatError) as excinfo:
            for delta in chat_stream(
                _messages(),
                on_retry=lambda attempt, exc, wait: retries.append(attempt),
                sleep_fn=lambda wait: None,
            ):
                received.append(delta)
    assert received
    assert excinfo.value.code == "stream_cut"
    assert excinfo.value.retryable is False
    assert retries == []


def test_stream_cut_logs_incomplete(monkeypatch, caplog) -> None:
    with serve(port=0, fail_mode="cut", fail_times=0) as url:
        _use_server(monkeypatch, url)
        with caplog.at_level(logging.INFO, logger="chat_client"):
            with pytest.raises(ChatError):
                list(chat_stream(_messages(), sleep_fn=lambda wait: None))
    events = [JsonFormatter().format(record) for record in caplog.records]
    incomplete = [event for event in events if '"event": "stream_incomplete"' in event]
    assert incomplete
    assert '"stream_completed": false' in incomplete[0]


def test_bad_json_is_not_retryable_non_stream(monkeypatch) -> None:
    # not_json 只出现在非流式：流式会先按 Content-Type 判成 not_sse。
    # chat() 本身没有重试循环；这里验证分类与 retryable，不伪造 sleep 断言。
    with serve(port=0, fail_mode="bad_json", fail_times=0) as url:
        _use_server(monkeypatch, url)
        with pytest.raises(ChatError) as excinfo:
            chat(_messages())
    assert excinfo.value.code == "not_json"
    assert excinfo.value.retryable is False


def test_bad_shape_stream_is_not_retried(monkeypatch) -> None:
    retries: list[int] = []
    with serve(port=0, fail_mode="bad_shape", fail_times=0) as url:
        _use_server(monkeypatch, url)
        with pytest.raises(ChatError) as excinfo:
            list(
                chat_stream(
                    _messages(),
                    on_retry=lambda attempt, exc, wait: retries.append(attempt),
                    sleep_fn=lambda wait: None,
                )
            )
    assert excinfo.value.code == "bad_shape"
    assert excinfo.value.retryable is False
    assert retries == []


def test_bad_shape_logs_chat_error(monkeypatch, caplog) -> None:
    with serve(port=0, fail_mode="bad_shape", fail_times=0) as url:
        _use_server(monkeypatch, url)
        with caplog.at_level(logging.INFO, logger="chat_client"):
            with pytest.raises(ChatError):
                list(chat_stream(_messages(), sleep_fn=lambda wait: None))
    events = [JsonFormatter().format(record) for record in caplog.records]
    assert any('"code": "bad_shape"' in event for event in events)


def test_timeout_is_retryable(monkeypatch) -> None:
    with serve(port=0, fail_mode="timeout", fail_times=0, timeout_delay_s=0.3) as url:
        _use_server(monkeypatch, url, SHIGUANG_CHAT_TIMEOUT="0.1", SHIGUANG_RETRY_MAX="0")
        with pytest.raises(ChatError) as excinfo:
            list(chat_stream(_messages(), sleep_fn=lambda wait: None))
    assert excinfo.value.code == "timeout"
    assert excinfo.value.retryable is True


@pytest.mark.parametrize(
    "error",
    [
        requests.Timeout("read timed out"),
        requests.ConnectionError("Read timed out"),
    ],
)
def test_mid_stream_timeout_is_not_reported_as_cut(monkeypatch, error) -> None:
    fake = _FakeStreamResponse(
        ['data: {"choices":[{"delta":{"content":"半"},"finish_reason":null}]}', ""],
        error=error,
    )
    monkeypatch.setattr("chat_client.requests.post", lambda *args, **kwargs: fake)
    _use_server(monkeypatch, "http://127.0.0.1:9")
    received: list[str] = []
    with pytest.raises(ChatError) as excinfo:
        for delta in chat_stream(_messages(), sleep_fn=lambda wait: None):
            received.append(delta)
    assert received
    assert excinfo.value.code == "timeout"
    assert excinfo.value.retryable is False


def test_finish_reason_length_is_truncated(monkeypatch) -> None:
    fake = _FakeStreamResponse(
        [
            'data: {"choices":[{"delta":{"content":"半"},"finish_reason":"length"}]}',
            "",
            "data: [DONE]",
            "",
        ]
    )
    monkeypatch.setattr("chat_client.requests.post", lambda *args, **kwargs: fake)
    _use_server(monkeypatch, "http://127.0.0.1:9")
    received: list[str] = []
    with pytest.raises(ChatError) as excinfo:
        for delta in chat_stream(_messages(), sleep_fn=lambda wait: None):
            received.append(delta)
    assert received
    assert excinfo.value.code == "truncated"
    assert excinfo.value.retryable is False


def test_unknown_finish_reason_is_complete(monkeypatch) -> None:
    fake = _FakeStreamResponse(
        [
            'data: {"choices":[{"delta":{"content":"半"},"finish_reason":"safety"}]}',
            "",
            "data: [DONE]",
            "",
        ]
    )
    monkeypatch.setattr("chat_client.requests.post", lambda *args, **kwargs: fake)
    _use_server(monkeypatch, "http://127.0.0.1:9")
    text = "".join(chat_stream(_messages(), sleep_fn=lambda wait: None))
    assert "半" in text


def test_content_filter_is_not_complete(monkeypatch) -> None:
    fake = _FakeStreamResponse(
        [
            'data: {"choices":[{"delta":{"content":"被"},"finish_reason":"content_filter"}]}',
            "",
            "data: [DONE]",
            "",
        ]
    )
    monkeypatch.setattr("chat_client.requests.post", lambda *args, **kwargs: fake)
    _use_server(monkeypatch, "http://127.0.0.1:9")
    received: list[str] = []
    with pytest.raises(ChatError) as excinfo:
        for delta in chat_stream(_messages(), sleep_fn=lambda wait: None):
            received.append(delta)
    assert received
    assert excinfo.value.code == "filtered"
    assert excinfo.value.retryable is False


def test_logs_do_not_include_user_text_or_key(monkeypatch, caplog) -> None:
    with serve(port=0) as url:
        _use_server(monkeypatch, url, SHIGUANG_CHAT_API_KEY="sk-test-secret")
        with caplog.at_level(logging.INFO, logger="chat_client"):
            list(chat_stream([{"role": "user", "content": "我的手机号 13800000000"}]))
    formatted = "\n".join(JsonFormatter().format(record) for record in caplog.records)
    assert "13800000000" not in formatted
    assert "sk-test-secret" not in formatted
    assert "chat.response" in formatted
