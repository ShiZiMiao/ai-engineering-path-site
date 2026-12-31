"""第 3 章模型：可配置宽度的多层 MLP，输出 logits。

隐藏层沿用第 1/2 章的 Sigmoid；不使用 BN/Dropout，保证
梯度累积与真实大 batch 严格可比。激活函数对比在第 5 章。
"""

from __future__ import annotations

import torch.nn as nn
from torch import Tensor


class AuditMLP(nn.Module):
    """in_dim → hidden × depth → 1；forward 返回 logits (n, 1)。"""

    def __init__(
        self,
        in_dim: int = 64,
        hidden: int = 1024,
        depth: int = 3,
        n_out: int = 1,
    ) -> None:
        super().__init__()
        if depth < 1:
            raise ValueError("depth 必须 >= 1")
        layers: list[nn.Module] = []
        prev = in_dim
        for _ in range(depth):
            layers.append(nn.Linear(prev, hidden))
            layers.append(nn.Sigmoid())
            prev = hidden
        layers.append(nn.Linear(prev, n_out))
        self.net = nn.Sequential(*layers)

    def forward(self, x: Tensor) -> Tensor:
        return self.net(x)


def count_parameters(model: nn.Module) -> int:
    """返回可训练参数个数，用于显存账本与实验记录。"""
    return sum(p.numel() for p in model.parameters() if p.requires_grad)


def build_model(
    in_dim: int = 64,
    hidden: int = 1024,
    depth: int = 3,
) -> AuditMLP:
    """构造本章默认模型（约 2.1M 参数）。"""
    return AuditMLP(in_dim=in_dim, hidden=hidden, depth=depth)
