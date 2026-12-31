"""练习测试：默认全部 skip；做完一个 TODO 就删掉对应 skip。"""

from __future__ import annotations

import pytest
import torch
from practice import (
    generalization_gap_todo,
    inverted_dropout_scale_todo,
    is_no_decay_todo,
    manual_adamw_step_todo,
    manual_batch_norm_todo,
    manual_layer_norm_todo,
    summarize_ablation_todo,
    warmup_cosine_factor_todo,
)


@pytest.mark.skip(reason="TODO: 必做 1")
def test_generalization_gap_todo() -> None:
    assert generalization_gap_todo(0.1, 0.4) == pytest.approx(0.3)


@pytest.mark.skip(reason="TODO: 必做 2")
def test_is_no_decay_todo() -> None:
    assert is_no_decay_todo("head.bias", 1) is True
    assert is_no_decay_todo("blocks.0.linear.weight", 2) is False


@pytest.mark.skip(reason="TODO: 必做 3")
def test_inverted_dropout_scale_todo() -> None:
    assert inverted_dropout_scale_todo(0.5) == pytest.approx(2.0)


@pytest.mark.skip(reason="TODO: 必做 4")
def test_manual_layer_norm_todo() -> None:
    x = torch.randn(2, 4)
    out = manual_layer_norm_todo(
        x,
        torch.ones(4),
        torch.zeros(4),
    )
    assert torch.allclose(out.mean(dim=-1), torch.zeros(2), atol=1e-5)


@pytest.mark.skip(reason="TODO: 必做 5")
def test_warmup_cosine_factor_todo() -> None:
    assert warmup_cosine_factor_todo(0, 10, 2) == pytest.approx(0.5)
    assert warmup_cosine_factor_todo(10, 10, 2) == pytest.approx(0.0)


@pytest.mark.skip(reason="TODO: 必做 6")
def test_summarize_ablation_todo() -> None:
    mean, std = summarize_ablation_todo([0.2, 0.2, 0.2])
    assert mean == pytest.approx(0.2)
    assert std == pytest.approx(0.0)


@pytest.mark.skip(reason="TODO: L3 挑战 1")
def test_manual_adamw_step_todo() -> None:
    param = torch.tensor([1.0])
    grad = torch.tensor([0.1])
    m = torch.zeros(1)
    v = torch.zeros(1)
    new_param, new_m, new_v = manual_adamw_step_todo(param, grad, m, v, step=1, lr=0.1)
    assert new_param.shape == param.shape
    assert new_m.shape == m.shape
    assert new_v.shape == v.shape


@pytest.mark.skip(reason="TODO: L3 挑战 2")
def test_manual_batch_norm_todo() -> None:
    x = torch.randn(4, 3)
    out, mean, var = manual_batch_norm_todo(x)
    assert out.shape == x.shape
    assert mean.shape == (1, 3)
    assert var.shape == (1, 3)
