"""第 3 章数据：64 维合成审核特征与二分类标签。

这不是拾光集市的平台数据，也不对应真实字段；只用于显存、吞吐、
混合精度与梯度累积的机制实验。seed 固定，运行时不联网。
"""

from __future__ import annotations

import torch
from torch import Tensor


def make_audit_data(
    n_samples: int = 4096,
    in_dim: int = 64,
    seed: int = 303,
) -> tuple[Tensor, Tensor]:
    """生成合成二分类数据；返回 x (n, in_dim)、y (n, 1)。"""
    if n_samples < 1 or in_dim < 1:
        raise ValueError("n_samples/in_dim 必须 >= 1")
    generator = torch.Generator().manual_seed(seed)
    x = torch.randn(n_samples, in_dim, generator=generator)
    teacher = torch.randn(in_dim, 1, generator=generator)
    logits = x @ teacher / in_dim**0.5
    logits = logits + 0.1 * torch.randn(n_samples, 1, generator=generator)
    y = (logits > 0.0).float()
    return x, y


def split_data(
    x: Tensor,
    y: Tensor,
    val_ratio: float = 0.2,
    seed: int = 7,
) -> tuple[Tensor, Tensor, Tensor, Tensor]:
    """按比例切 train/val；返回 x_train, y_train, x_val, y_val。"""
    if not 0.0 < val_ratio < 1.0:
        raise ValueError("val_ratio 必须在 (0, 1) 内")
    generator = torch.Generator().manual_seed(seed)
    perm = torch.randperm(x.shape[0], generator=generator)
    n_val = int(x.shape[0] * val_ratio)
    val_idx = perm[:n_val]
    train_idx = perm[n_val:]
    return x[train_idx], y[train_idx], x[val_idx], y[val_idx]
