"""手写 LayerNorm/RMSNorm 与 PyTorch 的数值对照。"""

from __future__ import annotations

import torch
from norm import RMSNorm, compare_layer_norm, compare_rms_norm, manual_layer_norm


def test_manual_layer_norm_matches_pytorch() -> None:
    x = torch.randn(4, 8)
    assert compare_layer_norm(x) < 1e-6


def test_manual_layer_norm_with_weight_bias() -> None:
    x = torch.randn(4, 8)
    weight = torch.randn(8)
    bias = torch.randn(8)
    out = manual_layer_norm(x, weight, bias)
    mean = x.mean(dim=-1, keepdim=True)
    var = x.var(dim=-1, unbiased=False, keepdim=True)
    expected = (x - mean) / torch.sqrt(var + 1e-5) * weight + bias
    assert out.shape == x.shape
    assert torch.allclose(out, expected, atol=1e-6)


def test_manual_rms_norm_matches_pytorch() -> None:
    x = torch.randn(4, 8)
    assert compare_rms_norm(x) < 1e-6


def test_rms_norm_shape() -> None:
    norm = RMSNorm(8)
    out = norm(torch.randn(4, 8))
    assert out.shape == (4, 8)
