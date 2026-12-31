"""第 4 章模型：Sigmoid 隐藏层的 MLP，以及容量不足用的线性模型。

隐藏层沿用第 1/2/3 章的 Sigmoid；不使用 BN/Dropout，保证本章的
初始化/学习率/梯度读数不被归一化层或随机失活干扰。激活函数、BN/LN
与优化器的系统比较在第 5 章。
"""

from __future__ import annotations

import torch
import torch.nn as nn
from torch import Tensor


class DebugMLP(nn.Module):
    """in_dim → hidden × depth → 1；默认返回 logits (n, 1)。"""

    def __init__(
        self,
        in_dim: int = 8,
        hidden: int = 32,
        depth: int = 2,
        output_sigmoid: bool = False,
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
        layers.append(nn.Linear(prev, 1))
        self.net = nn.Sequential(*layers)
        self.output_sigmoid = output_sigmoid

    def forward(self, x: Tensor) -> Tensor:
        out = self.net(x)
        return torch.sigmoid(out) if self.output_sigmoid else out

    @property
    def first_layer(self) -> nn.Linear:
        """第一层 Linear；用于看首层激活统计。"""
        layer = self.net[0]
        if not isinstance(layer, nn.Linear):
            raise TypeError("first_layer 期望 nn.Linear")
        return layer

    def output_parameters(self) -> list[nn.Parameter]:
        """最后一层 Linear 的参数；用于 partial-optimizer 故障。"""
        layer = self.net[-1]
        if not isinstance(layer, nn.Linear):
            raise TypeError("output layer 期望 nn.Linear")
        return list(layer.parameters())


class LinearModel(nn.Module):
    """单层线性模型；用来制造“容量不足”的欠拟合对照。"""

    def __init__(self, in_dim: int = 8) -> None:
        super().__init__()
        self.linear = nn.Linear(in_dim, 1)
        self.output_sigmoid = False

    def forward(self, x: Tensor) -> Tensor:
        return self.linear(x)

    @property
    def first_layer(self) -> nn.Linear:
        return self.linear

    def output_parameters(self) -> list[nn.Parameter]:
        return list(self.linear.parameters())


def zero_init(model: nn.Module) -> None:
    """把所有 Linear 的权重和偏置置零；制造对称性/零梯度故障。"""
    with torch.no_grad():
        for module in model.modules():
            if isinstance(module, nn.Linear):
                module.weight.zero_()
                module.bias.zero_()


def count_parameters(model: nn.Module) -> int:
    """返回可训练参数个数。"""
    return sum(p.numel() for p in model.parameters() if p.requires_grad)


def build_model(
    in_dim: int = 8,
    hidden: int = 32,
    depth: int = 2,
    *,
    linear: bool = False,
    output_sigmoid: bool = False,
) -> nn.Module:
    """构造本章模型；linear=True 时用容量不足的线性模型。"""
    if linear:
        return LinearModel(in_dim=in_dim)
    return DebugMLP(
        in_dim=in_dim,
        hidden=hidden,
        depth=depth,
        output_sigmoid=output_sigmoid,
    )
