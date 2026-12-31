"""模型形状、参数量与无 BN/Dropout 测试。"""

from __future__ import annotations

import torch
from model import AuditMLP, build_model, count_parameters


def test_default_parameter_count() -> None:
    model = build_model(64, 1024, 3)
    assert count_parameters(model) == 2_166_785


def test_forward_shape() -> None:
    model = AuditMLP(in_dim=16, hidden=32, depth=2)
    x = torch.randn(5, 16)
    out = model(x)
    assert out.shape == (5, 1)


def test_no_batchnorm_or_dropout() -> None:
    model = build_model(16, 32, 2)
    names = {type(module).__name__ for module in model.modules()}
    assert "BatchNorm1d" not in names
    assert "BatchNorm2d" not in names
    assert "Dropout" not in names


def test_depth_must_be_positive() -> None:
    try:
        AuditMLP(depth=0)
    except ValueError as exc:
        assert "depth" in str(exc)
    else:
        raise AssertionError("depth=0 应报错")
