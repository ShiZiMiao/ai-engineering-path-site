"""第 5 章归一化层：手写 LayerNorm/RMSNorm，并与 PyTorch 对照。

本章只处理 (N, D) 的表格特征；CNN 的 (N, C, H, W) 在第 6 章，
Transformer 里的 LN/RMSNorm 位置在第 8 章。`RMSNorm` 同时供模型使用，
避免 `nn.RMSNorm` 在不同 PyTorch 版本里的可用性差异。
"""

from __future__ import annotations

import torch
import torch.nn as nn
from torch import Tensor


def manual_layer_norm(
    x: Tensor,
    weight: Tensor | None = None,
    bias: Tensor | None = None,
    eps: float = 1e-5,
) -> Tensor:
    """按最后一维做 LayerNorm；weight/bias 可选。"""
    mean = x.mean(dim=-1, keepdim=True)
    var = x.var(dim=-1, unbiased=False, keepdim=True)
    out = (x - mean) / torch.sqrt(var + eps)
    if weight is not None:
        out = out * weight
    if bias is not None:
        out = out + bias
    return out


class ManualLayerNorm(nn.Module):
    """带可学习 γ/β 的 LayerNorm；用来和 `nn.LayerNorm` 对照。"""

    def __init__(self, dim: int, eps: float = 1e-5) -> None:
        super().__init__()
        self.eps = eps
        self.weight = nn.Parameter(torch.ones(dim))
        self.bias = nn.Parameter(torch.zeros(dim))

    def forward(self, x: Tensor) -> Tensor:
        return manual_layer_norm(x, self.weight, self.bias, self.eps)


class RMSNorm(nn.Module):
    """只除均方根、不减均值的归一化；LLM 里常见。"""

    def __init__(self, dim: int, eps: float = 1e-6) -> None:
        super().__init__()
        self.eps = eps
        self.weight = nn.Parameter(torch.ones(dim))

    def forward(self, x: Tensor) -> Tensor:
        rms = x.pow(2).mean(dim=-1, keepdim=True).add(self.eps).sqrt()
        return x / rms * self.weight


def compare_layer_norm(x: Tensor) -> float:
    """手写 LayerNorm 与 `nn.LayerNorm` 的最大绝对误差。"""
    ref = nn.LayerNorm(x.shape[-1])
    ours = ManualLayerNorm(x.shape[-1])
    with torch.no_grad():
        ours.weight.copy_(ref.weight)
        ours.bias.copy_(ref.bias)
        diff = (ours(x) - ref(x)).abs().max()
    return float(diff.item())


def compare_rms_norm(x: Tensor) -> float:
    """手写 RMSNorm 与 `nn.RMSNorm`（若可用）的最大绝对误差。"""
    ours = RMSNorm(x.shape[-1])
    if hasattr(nn, "RMSNorm"):
        ref = nn.RMSNorm(x.shape[-1], eps=ours.eps)
        with torch.no_grad():
            ref.weight.copy_(ours.weight)
            diff = (ours(x) - ref(x)).abs().max()
        return float(diff.item())

    rms = x.pow(2).mean(dim=-1, keepdim=True).add(ours.eps).sqrt()
    manual = x / rms * ours.weight
    return float((ours(x) - manual).abs().max().item())
