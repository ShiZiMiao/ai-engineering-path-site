"""第 6 章模型：拉平 MLP 对照与小 CNN。

SmallCNN 的结构固定为：
    Conv3×3(3→8) → BN → ReLU → MaxPool2×2
    Conv3×3(8→16) → BN → ReLU → MaxPool2×2
    Conv3×3(16→32) → BN → ReLU → GAP
    Linear(32→3)

参数量约 6.2k；FlattenMLP 约 196.9k。两者用同一训练预算对比，用来说明
空间归纳偏置，而不是宣称“CNN 永远更好”。
"""

from __future__ import annotations

import torch
import torch.nn as nn
from torch import Tensor


class FlattenMLP(nn.Module):
    """把 (N,3,32,32) 拉平成 (N,3072) 后接两层 MLP；naive baseline。"""

    def __init__(self, in_shape: tuple[int, int, int] = (3, 32, 32), hidden: int = 64) -> None:
        super().__init__()
        in_dim = int(in_shape[0] * in_shape[1] * in_shape[2])
        self.flatten = nn.Flatten()
        self.net = nn.Sequential(
            nn.Linear(in_dim, hidden),
            nn.ReLU(),
            nn.Linear(hidden, 3),
        )

    def forward(self, x: Tensor) -> Tensor:
        return self.net(self.flatten(x))


class SmallCNN(nn.Module):
    """三分类小 CNN；forward 返回 logits，不接 softmax。"""

    def __init__(self, num_classes: int = 3) -> None:
        super().__init__()
        self.features = nn.Sequential(
            nn.Conv2d(3, 8, kernel_size=3, padding=1),
            nn.BatchNorm2d(8),
            nn.ReLU(),
            nn.MaxPool2d(kernel_size=2),
            nn.Conv2d(8, 16, kernel_size=3, padding=1),
            nn.BatchNorm2d(16),
            nn.ReLU(),
            nn.MaxPool2d(kernel_size=2),
            nn.Conv2d(16, 32, kernel_size=3, padding=1),
            nn.BatchNorm2d(32),
            nn.ReLU(),
            nn.AdaptiveAvgPool2d(1),
        )
        self.head = nn.Linear(32, num_classes)

    def forward(self, x: Tensor) -> Tensor:
        x = self.features(x)
        x = torch.flatten(x, start_dim=1)
        return self.head(x)


def build_model(name: str, num_classes: int = 3) -> nn.Module:
    """按名字构造模型；只支持本章的两种。"""
    if name == "mlp":
        return FlattenMLP()
    if name == "cnn":
        return SmallCNN(num_classes=num_classes)
    raise ValueError(f"未知 model: {name}")


def count_parameters(model: nn.Module) -> int:
    """只数需要梯度的参数；BN 的 running stats 不算。"""
    return sum(parameter.numel() for parameter in model.parameters() if parameter.requires_grad)


def shape_report(model: nn.Module, sample: Tensor) -> list[tuple[str, tuple[int, ...], int]]:
    """跑一遍前向，记录每个叶子层的输出形状与参数量。

    容器层（Sequential/Module）跳过；BatchNorm 的 running stats 不是
    可训练参数，参数量按 affine 的 weight/bias 计。
    """
    rows: list[tuple[str, tuple[int, ...], int]] = []
    handles = []

    for name, module in model.named_modules():
        if len(list(module.children())) > 0:
            continue

        def hook(
            _module: nn.Module,
            _inputs: tuple[Tensor, ...],
            output: Tensor,
            layer_name: str = name,
        ) -> None:
            params = sum(p.numel() for p in _module.parameters())
            rows.append((layer_name, tuple(output.shape), params))

        handles.append(module.register_forward_hook(hook))

    was_training = model.training
    model.eval()
    try:
        with torch.no_grad():
            model(sample)
    finally:
        for handle in handles:
            handle.remove()
        model.train(was_training)
    return rows
