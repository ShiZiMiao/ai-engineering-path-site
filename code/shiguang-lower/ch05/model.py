"""第 5 章模型：可换激活/归一化/Dropout 的小 MLP。

每个隐藏块的顺序是 Linear → Norm → Activation → Dropout；输出层只出一个
logit。默认 ReLU、无归一化、无 Dropout，保证基线先暴露过拟合，再逐项加
正则化/归一化。模型只处理 (N, D) 表格特征，不涉及 CNN/Transformer。
"""

from __future__ import annotations

import torch
import torch.nn as nn
from norm import RMSNorm
from torch import Tensor


def make_activation(name: str) -> nn.Module:
    """按名字构造激活层；只支持本章比较的三种。"""
    if name == "relu":
        return nn.ReLU()
    if name == "sigmoid":
        return nn.Sigmoid()
    if name == "tanh":
        return nn.Tanh()
    raise ValueError(f"未知 activation: {name}")


def make_norm(name: str, dim: int) -> nn.Module:
    """按名字构造归一化层；none 用 Identity 占位。"""
    if name == "none":
        return nn.Identity()
    if name == "bn":
        return nn.BatchNorm1d(dim)
    if name == "ln":
        return nn.LayerNorm(dim)
    if name == "rms":
        return RMSNorm(dim)
    raise ValueError(f"未知 norm: {name}")


class Block(nn.Module):
    """Linear → Norm → Activation → Dropout。"""

    def __init__(
        self,
        in_dim: int,
        out_dim: int,
        *,
        activation: str = "relu",
        norm: str = "none",
        dropout: float = 0.0,
    ) -> None:
        super().__init__()
        if not 0.0 <= dropout < 1.0:
            raise ValueError("dropout 必须在 [0, 1) 之间")
        self.linear = nn.Linear(in_dim, out_dim)
        self.norm = make_norm(norm, out_dim)
        self.activation = make_activation(activation)
        self.dropout = nn.Dropout(dropout) if dropout > 0.0 else nn.Identity()

    def forward(self, x: Tensor) -> Tensor:
        x = self.linear(x)
        x = self.norm(x)
        x = self.activation(x)
        return self.dropout(x)


class RecipeMLP(nn.Module):
    """in_dim → hidden × depth → 1；返回 logits。"""

    def __init__(
        self,
        in_dim: int = 16,
        hidden: int = 64,
        depth: int = 2,
        *,
        activation: str = "relu",
        norm: str = "none",
        dropout: float = 0.0,
    ) -> None:
        super().__init__()
        if depth < 1:
            raise ValueError("depth 必须 >= 1")
        blocks: list[nn.Module] = []
        prev = in_dim
        for _ in range(depth):
            blocks.append(
                Block(
                    prev,
                    hidden,
                    activation=activation,
                    norm=norm,
                    dropout=dropout,
                )
            )
            prev = hidden
        self.blocks = nn.ModuleList(blocks)
        self.head = nn.Linear(prev, 1)

    def forward(self, x: Tensor) -> Tensor:
        for block in self.blocks:
            x = block(x)
        return self.head(x)

    def dead_unit_ratio(self, x: Tensor) -> float:
        """ReLU 隐藏层输出 <=0 的比例；没有 ReLU 时返回 nan。"""
        ratios: list[float] = []
        was_training = self.training
        self.eval()
        with torch.no_grad():
            for block in self.blocks:
                x = block.linear(x)
                x = block.norm(x)
                x = block.activation(x)
                if isinstance(block.activation, nn.ReLU):
                    ratios.append(float((x <= 0).float().mean().item()))
                x = block.dropout(x)
        self.train(was_training)
        return sum(ratios) / len(ratios) if ratios else float("nan")


def dead_unit_ratio(model: nn.Module, x: Tensor) -> float:
    """模型的 ReLU 死单元比例；非 RecipeMLP 返回 nan。"""
    if isinstance(model, RecipeMLP):
        return model.dead_unit_ratio(x)
    return float("nan")


def count_parameters(model: nn.Module) -> int:
    """返回可训练参数个数。"""
    return sum(p.numel() for p in model.parameters() if p.requires_grad)
