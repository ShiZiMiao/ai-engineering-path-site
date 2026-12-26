"""第 2 章模型：两层 MLP（2 → n_hidden → 1），输出 logits。

隐藏层用 Sigmoid，与第 1 章一致；输出层不加 Sigmoid，交给
BCEWithLogitsLoss 做数值稳定的 Sigmoid + BCE。dropout 只用于
mode-demo 的开关演示，主模型默认 identity，checkpoint 不含 Dropout。
"""

from __future__ import annotations

import torch.nn as nn
from torch import Tensor


class MLP(nn.Module):
    """两层全连接网络；forward 返回 logits，形状 (n, 1)。"""

    def __init__(
        self,
        n_in: int = 2,
        n_hidden: int = 8,
        n_out: int = 1,
        dropout: float = 0.0,
    ) -> None:
        super().__init__()
        self.fc1 = nn.Linear(n_in, n_hidden)
        self.act = nn.Sigmoid()
        self.drop = nn.Dropout(dropout) if dropout > 0.0 else nn.Identity()
        self.fc2 = nn.Linear(n_hidden, n_out)

    def forward(self, x: Tensor) -> Tensor:
        x = self.fc1(x)
        x = self.act(x)
        x = self.drop(x)
        return self.fc2(x)


def count_parameters(model: nn.Module) -> int:
    """返回可训练参数个数，用于观察模型规模。"""
    return sum(p.numel() for p in model.parameters() if p.requires_grad)
