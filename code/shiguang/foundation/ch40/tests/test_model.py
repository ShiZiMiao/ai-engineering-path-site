"""模型输出形状、初始化与容量对照测试（CPU）。"""

from __future__ import annotations

import torch
from model import DebugMLP, LinearModel, build_model, count_parameters, zero_init


def test_debug_mlp_output_shape() -> None:
    model = DebugMLP(in_dim=8, hidden=16, depth=2)
    out = model(torch.randn(4, 8))
    assert out.shape == (4, 1)


def test_output_sigmoid_range() -> None:
    model = DebugMLP(in_dim=8, hidden=16, depth=1, output_sigmoid=True)
    out = model(torch.randn(4, 8))
    assert bool((out >= 0.0).all())
    assert bool((out <= 1.0).all())


def test_zero_init_makes_parameters_zero() -> None:
    model = DebugMLP(in_dim=8, hidden=16, depth=2)
    zero_init(model)
    for param in model.parameters():
        assert float(param.abs().max()) == 0.0


def test_linear_model_and_parameter_count() -> None:
    linear = LinearModel(in_dim=8)
    assert count_parameters(linear) == 9
    mlp = build_model(in_dim=8, hidden=16, depth=2)
    assert isinstance(mlp, DebugMLP)
    assert count_parameters(mlp) > 0
