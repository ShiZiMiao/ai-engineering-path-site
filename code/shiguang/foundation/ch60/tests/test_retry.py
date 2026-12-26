from __future__ import annotations

from chat_client import ChatResult
from extract import extract_with_retry


def _result(text: str) -> ChatResult:
    return ChatResult(text=text, prompt_tokens=10, completion_tokens=5, raw={})


VALID = '{"item_id":"SP001","intent":"price","budget_yuan":260,"needs_human":true}'


def test_retry_then_success() -> None:
    calls: list[list[dict[str, str]]] = []

    def fake(messages: list[dict[str, str]]) -> ChatResult:
        calls.append(messages)
        if len(calls) == 1:
            return _result(
                '{"item_id":"SP001","intent":"price","budget_yuan":"三百","needs_human":true}'
            )
        return _result(VALID)

    result = extract_with_retry("SP001 能便宜点吗？260 行不行？", chat_fn=fake)
    assert result.attempts == 2
    assert result.fallback is False
    assert result.inquiry.budget_yuan == 260
    assert len(calls) == 2
    assert len(result.attempts_log) == 2
    assert result.attempts_log[0].error is not None
    assert result.attempts_log[1].error is None
    assert result.attempts_log[0].input_user == "SP001 能便宜点吗？260 行不行？"
    assert "上一次输出没有通过校验" in result.attempts_log[1].input_user
    feedback = calls[1][-1]["content"]
    assert "budget_yuan" in feedback
    assert "valid integer" in feedback


def test_pii_is_redacted_before_model() -> None:
    calls: list[list[dict[str, str]]] = []

    def fake(messages: list[dict[str, str]]) -> ChatResult:
        calls.append(messages)
        return _result(VALID)

    result = extract_with_retry("SP001 还在吗？电话 13800000000", chat_fn=fake)
    assert "13800000000" not in result.safe_text
    assert "[手机号]" in result.safe_text
    assert "13800000000" not in calls[0][-1]["content"]


def test_bare_phone_does_not_become_budget() -> None:
    def fake(messages: list[dict[str, str]]) -> ChatResult:
        return _result(
            '{"item_id":"SP001","intent":"availability","budget_yuan":null,"needs_human":false}'
        )

    result = extract_with_retry("SP001 还在吗？13800000000", chat_fn=fake)
    assert result.safe_text == "SP001 还在吗？[手机号]"
    assert result.inquiry.budget_yuan is None
    assert result.inquiry.needs_human is True


def test_sensitive_topic_forces_human() -> None:
    def fake(messages: list[dict[str, str]]) -> ChatResult:
        return _result(
            '{"item_id":"SP001","intent":"other","budget_yuan":null,"needs_human":false}'
        )

    result = extract_with_retry("SP001 能退款吗？", chat_fn=fake)
    assert result.fallback is False
    assert result.inquiry.needs_human is True


def test_output_guard_retries() -> None:
    calls: list[list[dict[str, str]]] = []

    def fake(messages: list[dict[str, str]]) -> ChatResult:
        calls.append(messages)
        if len(calls) == 1:
            return _result(
                '{"item_id":"SP001","intent":"other","budget_yuan":null,'
                '"needs_human":true,"note":"保证退款"}'
            )
        return _result(VALID)

    result = extract_with_retry("SP001 多少钱？", chat_fn=fake)
    assert result.attempts == 2
    assert result.fallback is False
    assert "护栏" in calls[1][-1]["content"]


def test_fallback_after_max_attempts() -> None:
    calls: list[list[dict[str, str]]] = []

    def fake(messages: list[dict[str, str]]) -> ChatResult:
        calls.append(messages)
        return _result("抱歉，我无法按要求输出。")

    result = extract_with_retry("SP001 还在吗？", chat_fn=fake)
    assert result.attempts == 3
    assert result.fallback is True
    assert result.inquiry.needs_human is True
    assert result.inquiry.item_id is None
    assert len(calls) == 3


def test_business_error_gets_feedback() -> None:
    calls: list[list[dict[str, str]]] = []

    def fake(messages: list[dict[str, str]]) -> ChatResult:
        calls.append(messages)
        if len(calls) == 1:
            return _result(
                '{"item_id":"SP999","intent":"price","budget_yuan":null,"needs_human":true}'
            )
        return _result('{"item_id":"SP001","intent":"price","budget_yuan":null,"needs_human":true}')

    result = extract_with_retry("SP001 多少钱？", chat_fn=fake)
    assert result.attempts == 2
    assert result.fallback is False
    assert "SP999" in calls[1][-1]["content"]
