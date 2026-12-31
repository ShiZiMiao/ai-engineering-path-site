from __future__ import annotations

import pytest

from state import (
    SYSTEM_PROMPT,
    append_assistant,
    append_user,
    can_regenerate,
    clear_messages,
    drop_last_assistant,
    export_markdown,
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


def test_can_regenerate_requires_user_then_assistant() -> None:
    messages = new_messages()
    assert not can_regenerate(messages)

    messages = append_user(messages, "SP001 还在吗？")
    assert not can_regenerate(messages)

    messages = append_assistant(messages, "还在。")
    assert can_regenerate(messages)

    messages = append_user(messages, "成色怎么样？")
    assert not can_regenerate(messages)


def test_can_regenerate_rejects_assistant_without_user() -> None:
    messages = append_assistant(new_messages(), "没有对应问题的回答")
    assert not can_regenerate(messages)


def test_drop_last_assistant_is_pure_and_keeps_user() -> None:
    messages = append_assistant(append_user(new_messages(), "SP001 还在吗？"), "还在。")
    trimmed = drop_last_assistant(messages)

    assert len(messages) == 3
    assert [message["role"] for message in trimmed] == ["system", "user"]
    assert trimmed[-1]["content"] == "SP001 还在吗？"
    assert last_role(trimmed) == "user"


def test_drop_last_assistant_rejects_incomplete_turn() -> None:
    messages = append_user(new_messages(), "SP001 还在吗？")
    with pytest.raises(ValueError):
        drop_last_assistant(messages)
    with pytest.raises(ValueError):
        drop_last_assistant(new_messages())


def test_regenerate_flow_keeps_single_user() -> None:
    messages = append_assistant(append_user(new_messages(), "SP001 还在吗？"), "还在。")
    messages = append_assistant(append_user(messages, "成色怎么样？"), "九成新。")

    trimmed = drop_last_assistant(messages)
    regenerated = append_assistant(trimmed, "成色不错，九成新。")

    assert [message["role"] for message in regenerated] == [
        "system",
        "user",
        "assistant",
        "user",
        "assistant",
    ]
    assert regenerated[-2] == {"role": "user", "content": "成色怎么样？"}
    assert (
        sum(
            1
            for message in regenerated
            if message["role"] == "user" and message["content"] == "成色怎么样？"
        )
        == 1
    )
    assert regenerated[-1] == {"role": "assistant", "content": "成色不错，九成新。"}


def test_export_markdown_includes_visible_turns_only() -> None:
    messages = new_messages()
    messages = append_user(messages, "SP001 还在吗？")
    messages = append_assistant(messages, "还在，挂牌价 128 元。")
    text = export_markdown(messages)

    assert text.startswith("# 拾光集市客服对话\n\n")
    assert "## 用户\n\nSP001 还在吗？" in text
    assert "## 助手\n\n还在，挂牌价 128 元。" in text
    assert "system" not in text
    assert SYSTEM_PROMPT not in text
    assert text.endswith("\n")


def test_export_markdown_multiple_turns_in_order() -> None:
    messages = new_messages()
    messages = append_user(messages, "第一问")
    messages = append_assistant(messages, "第一答")
    messages = append_user(messages, "第二问")
    messages = append_assistant(messages, "第二答")

    assert export_markdown(messages) == (
        "# 拾光集市客服对话\n\n"
        "## 用户\n\n第一问\n\n"
        "## 助手\n\n第一答\n\n"
        "## 用户\n\n第二问\n\n"
        "## 助手\n\n第二答\n"
    )


def test_export_markdown_empty_history_has_title_only() -> None:
    assert export_markdown(new_messages()) == "# 拾光集市客服对话\n"
