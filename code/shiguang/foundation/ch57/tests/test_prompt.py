"""Tests for the controlled prompt parser."""

from __future__ import annotations

import pytest

from prompt import condition_indices, null_condition, parse_prompt, prompts_for_split


def test_parse_prompt() -> None:
    parsed = parse_prompt("红色的包，白色背景")
    assert parsed == {"category": "包", "color": "红色", "background": "白色"}
    assert condition_indices(parsed) == (0, 0, 0)


def test_null_condition_is_out_of_range() -> None:
    assert null_condition() == (4, 3, 2)


def test_invalid_prompt_raises() -> None:
    with pytest.raises(ValueError):
        parse_prompt("红色的鞋")
    with pytest.raises(ValueError):
        parse_prompt("红色和蓝色的包，白色背景")


def test_split_prompts() -> None:
    rows = prompts_for_split("test")
    assert len(rows) == 3
    assert all(row["prompt"].endswith("背景") for row in rows)
