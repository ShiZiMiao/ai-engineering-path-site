from __future__ import annotations

import pytest

from state import (
    SYSTEM_PROMPT,
    append_assistant,
    append_user,
    clear_messages,
    last_role,
    new_messages,
    visible_messages,
)


def test_new_messages_has_system_first() -> None:
    messages = new_messages()
    assert len(messages) == 1
    assert messages[0]["role"] == "system"
    assert messages[0]["content"] == SYSTEM_PROMPT


def test_append_user_and_assistant_are_pure() -> None:
    messages = new_messages()
    after_user = append_user(messages, "SP001 还在吗？")
    assert len(messages) == 1
    assert after_user[-1] == {"role": "user", "content": "SP001 还在吗？"}

    after_assistant = append_assistant(after_user, "还在。")
    assert len(after_user) == 2
    assert after_assistant[-1] == {"role": "assistant", "content": "还在。"}
    assert len(after_assistant) == 3


def test_visible_messages_skips_system() -> None:
    messages = append_user(new_messages(), "SP003 多少钱？")
    visible = visible_messages(messages)
    assert [message["role"] for message in visible] == ["user"]


def test_clear_keeps_system() -> None:
    messages = append_assistant(append_user(new_messages(), "你好"), "你好。")
    cleared = clear_messages()
    assert len(cleared) == 1
    assert cleared[0]["role"] == "system"
    assert len(messages) == 3


def test_append_rejects_empty_content() -> None:
    with pytest.raises(ValueError):
        append_user(new_messages(), "   ")
    with pytest.raises(ValueError):
        append_assistant(new_messages(), "")


def test_last_role() -> None:
    assert last_role([]) is None
    messages = new_messages()
    assert last_role(messages) == "system"
    messages = append_user(messages, "SP001 还在吗？")
    assert last_role(messages) == "user"
    messages = append_assistant(messages, "还在。")
    assert last_role(messages) == "assistant"
