"""模型结构、Dropout 与 BatchNorm 边界测试。"""

from __future__ import annotations

import pytest
import torch
from model import RecipeMLP, count_parameters


@pytest.mark.parametrize("norm", ["none", "bn", "ln", "rms"])
@pytest.mark.parametrize("activation", ["relu", "sigmoid", "tanh"])
def test_output_shape(norm: str, activation: str) -> None:
    model = RecipeMLP(
        in_dim=8,
        hidden=16,
        depth=2,
        norm=norm,
        activation=activation,
    )
    out = model(torch.randn(8, 8))
    assert out.shape == (8, 1)
    assert count_parameters(model) > 0


def test_dropout_is_disabled_in_eval() -> None:
    torch.manual_seed(0)
    model = RecipeMLP(in_dim=8, hidden=16, depth=2, dropout=0.5)
    x = torch.randn(16, 8)
    model.train()
    train_a = model(x)
    train_b = model(x)
    assert not torch.allclose(train_a, train_b)
    model.eval()
    with torch.no_grad():
        eval_a = model(x)
        eval_b = model(x)
    assert torch.allclose(eval_a, eval_b)


def test_batch_norm_rejects_batch_one_in_train() -> None:
    model = RecipeMLP(in_dim=8, hidden=16, depth=2, norm="bn")
    model.train()
    with pytest.raises(ValueError):
        model(torch.randn(1, 8))
