"""练习测试：默认全部 skip；做完一个 TODO 就删掉对应 skip。"""

from __future__ import annotations

import pytest
from practice import (
    accumulation_equivalent_todo,
    activation_bytes_todo,
    auto_degrade_todo,
    checkpointed_forward_todo,
    fix_oom_config_todo,
    format_bytes_todo,
    memory_summary_todo,
    optimizer_steps_todo,
)


@pytest.mark.skip(reason="TODO: 必做 1")
def test_activation_bytes_todo() -> None:
    assert activation_bytes_todo(8, 1024, 3) > 0


@pytest.mark.skip(reason="TODO: 必做 1")
def test_format_bytes_todo() -> None:
    assert format_bytes_todo(1024) == "1.0 KB"


@pytest.mark.skip(reason="TODO: 必做 3")
def test_optimizer_steps_todo() -> None:
    assert optimizer_steps_todo(256, 8, 4) == 8


@pytest.mark.skip(reason="TODO: 必做 3")
def test_accumulation_equivalent_todo() -> None:
    assert accumulation_equivalent_todo(8, 4, 32) is True


@pytest.mark.skip(reason="TODO: 必做 5")
def test_fix_oom_config_todo() -> None:
    config = fix_oom_config_todo(512, False, 1)
    assert config["batch_size"] < 512
    assert config["amp"] is True
    assert config["accum_steps"] > 1


@pytest.mark.skip(reason="TODO: L3 挑战 1")
def test_checkpointed_forward_todo() -> None:
    assert callable(checkpointed_forward_todo)


@pytest.mark.skip(reason="TODO: L3 挑战 2")
def test_memory_summary_todo() -> None:
    assert isinstance(memory_summary_todo(), str)


@pytest.mark.skip(reason="TODO: L3 挑战 3")
def test_auto_degrade_todo() -> None:
    assert len(auto_degrade_todo(3, 512, 1)) == 3
