"""从零 LoRA：低秩分支、注入、合并与参数量。

主训练用 `peft`（见 `train_sft.py`）；本文件只负责讲清原理并给 pytest 单测。
"""

from __future__ import annotations

import math
from typing import Iterable

import torch
from torch import nn
from torch.nn import functional as F


class LoRALinear(nn.Module):
    """冻住原 Linear，在旁边加一条低秩分支 B @ A。"""

    def __init__(self, base: nn.Linear, r: int = 8, alpha: int = 16, dropout: float = 0.0):
        super().__init__()
        if r <= 0:
            raise ValueError("r 必须为正整数")
        self.base = base
        self.r = r
        self.alpha = alpha
        self.scaling = alpha / r
        self.lora_A = nn.Parameter(torch.empty(r, base.in_features))
        self.lora_B = nn.Parameter(torch.zeros(base.out_features, r))
        nn.init.kaiming_uniform_(self.lora_A, a=math.sqrt(5))
        self.dropout = nn.Dropout(dropout) if dropout > 0 else nn.Identity()
        for parameter in self.base.parameters():
            parameter.requires_grad = False
        self.merged = False

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        output = self.base(x)
        if self.merged:
            return output
        delta = F.linear(F.linear(self.dropout(x), self.lora_A), self.lora_B)
        return output + delta * self.scaling

    @torch.no_grad()
    def merge(self) -> nn.Linear:
        """把 B @ A 加回原权重；重复调用不会重复加。"""
        if self.merged:
            return self.base
        self.base.weight.data += self.scaling * (self.lora_B @ self.lora_A)
        self.merged = True
        return self.base


def count_trainable_parameters(model: nn.Module) -> tuple[int, int]:
    trainable = sum(p.numel() for p in model.parameters() if p.requires_grad)
    total = sum(p.numel() for p in model.parameters())
    return trainable, total


def inject_lora(
    model: nn.Module,
    target_modules: Iterable[str] = ("q_proj", "v_proj"),
    r: int = 8,
    alpha: int = 16,
    dropout: float = 0.0,
) -> nn.Module:
    """把名字命中的 nn.Linear 替换成 LoRALinear；其余参数全部冻结。"""
    targets = set(target_modules)
    for parameter in model.parameters():
        parameter.requires_grad = False
    replaced = 0
    for name, module in list(model.named_modules()):
        if not isinstance(module, nn.Linear):
            continue
        if name.split(".")[-1] not in targets:
            continue
        parent_name, _, child_name = name.rpartition(".")
        parent = model.get_submodule(parent_name) if parent_name else model
        setattr(parent, child_name, LoRALinear(module, r=r, alpha=alpha, dropout=dropout))
        replaced += 1
    if replaced == 0:
        raise ValueError(f"没有匹配到 target_modules={sorted(targets)}；先打印 named_modules 核对")
    return model


def merge_lora(model: nn.Module) -> nn.Module:
    for module in list(model.modules()):
        if isinstance(module, LoRALinear):
            module.merge()
    return model
