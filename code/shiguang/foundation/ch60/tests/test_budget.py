from __future__ import annotations

import pytest

from context import ContextBudgetError, fit_history

SYSTEM = {"role": "system", "content": "系统规则" * 5}


def test_fit_history_keeps_system_and_current_user() -> None:
    messages = [
        SYSTEM,
        {"role": "user", "content": "第一轮问题" * 5},
        {"role": "assistant", "content": "第一轮回答" * 5},
        {"role": "user", "content": "第二轮问题" * 5},
        {"role": "assistant", "content": "第二轮回答" * 5},
        {"role": "user", "content": "第三轮问题"},
    ]
    fitted, dropped = fit_history(messages, max_prompt_tokens=120, reserve_tokens=20)
    assert fitted[0] == SYSTEM
    assert fitted[-1]["content"] == "第三轮问题"
    assert dropped >= 2
    assert len(fitted) < len(messages)


def test_fit_history_raises_when_system_alone_too_big() -> None:
    messages = [SYSTEM, {"role": "user", "content": "问题"}]
    with pytest.raises(ContextBudgetError):
        fit_history(messages, max_prompt_tokens=20, reserve_tokens=10)
