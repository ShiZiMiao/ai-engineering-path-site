"""第 5 章数据：小样本 + 标签噪声的合成二分类。

这不是拾光集市的平台数据，也不对应真实字段。前 2 维是两月牙，其余维是
噪声；默认 512 条、按类别分层切 256/256，再给 12% 的标签翻转。小样本 +
标签噪声让基线出现可读的 train/val gap，后面才能比较正则化与优化器。
"""

from __future__ import annotations

import math

import torch
from torch import Tensor

DATA_SEED = 505
SPLIT_SEED = 17
NOISE = 0.15
LABEL_NOISE = 0.12


def _make_moons(
    n_samples: int,
    noise: float,
    generator: torch.Generator,
) -> tuple[Tensor, Tensor]:
    """生成两类各一半的两月牙；返回 (n, 2) 与 (n, 1)。"""
    if n_samples < 4 or n_samples % 2 != 0:
        raise ValueError("n_samples 必须是 >= 4 的偶数")

    half = n_samples // 2
    t1 = torch.rand(half, generator=generator) * math.pi
    x1 = torch.cos(t1)
    y1 = torch.sin(t1)

    t2 = torch.rand(half, generator=generator) * math.pi
    x2 = 1.0 - torch.cos(t2)
    y2 = 0.5 - torch.sin(t2)

    points = torch.stack([torch.cat([x1, x2]), torch.cat([y1, y2])], dim=1)
    points = points + torch.randn(n_samples, 2, generator=generator) * noise
    labels = torch.cat([torch.zeros(half), torch.ones(half)]).reshape(-1, 1)
    return points, labels


def make_recipe_data(
    n_samples: int = 512,
    in_dim: int = 16,
    noise: float = NOISE,
    label_noise: float = LABEL_NOISE,
    seed: int = DATA_SEED,
) -> tuple[Tensor, Tensor]:
    """生成小样本二分类数据；前 2 维是信号，其余是噪声。"""
    if in_dim < 2:
        raise ValueError("in_dim 必须 >= 2")
    if not 0.0 <= label_noise < 0.5:
        raise ValueError("label_noise 必须在 [0, 0.5) 之间")

    generator = torch.Generator().manual_seed(seed)
    points, labels = _make_moons(n_samples, noise, generator)
    if in_dim > 2:
        extra = torch.randn(n_samples, in_dim - 2, generator=generator) * 0.5
        points = torch.cat([points, extra], dim=1)

    if label_noise > 0.0:
        n_flip = int(round(n_samples * label_noise))
        if n_flip > 0:
            flip_idx = torch.randperm(n_samples, generator=generator)[:n_flip]
            labels[flip_idx] = 1.0 - labels[flip_idx]

    return points.float(), labels.float()


def split_data(
    x: Tensor,
    y: Tensor,
    val_ratio: float = 0.5,
    seed: int = SPLIT_SEED,
) -> tuple[Tensor, Tensor, Tensor, Tensor]:
    """按类别分层切 train/val；返回 x_train, y_train, x_val, y_val。"""
    if not 0.0 < val_ratio < 1.0:
        raise ValueError("val_ratio 必须在 (0, 1) 之间")
    if x.shape[0] != y.shape[0]:
        raise ValueError("x 与 y 的样本数不一致")

    generator = torch.Generator().manual_seed(seed)
    labels = y.reshape(-1).to(torch.int64)
    train_idx: list[int] = []
    val_idx: list[int] = []
    for label in (0, 1):
        idx = torch.nonzero(labels == label, as_tuple=False).flatten()
        if idx.numel() < 2:
            raise ValueError(f"类别 {label} 的样本太少，无法切分")
        idx = idx[torch.randperm(idx.numel(), generator=generator)]
        n_val = int(round(idx.numel() * val_ratio))
        n_val = min(max(n_val, 1), idx.numel() - 1)
        val_idx.extend(int(i) for i in idx[:n_val])
        train_idx.extend(int(i) for i in idx[n_val:])

    train_idx_t = torch.tensor(sorted(train_idx), dtype=torch.long)
    val_idx_t = torch.tensor(sorted(val_idx), dtype=torch.long)
    return x[train_idx_t], y[train_idx_t], x[val_idx_t], y[val_idx_t]


def standardize(
    train_x: Tensor,
    val_x: Tensor,
) -> tuple[Tensor, Tensor, Tensor, Tensor]:
    """用 train 的均值/标准差标准化；val 复用 train 的统计量。"""
    mean = train_x.mean(dim=0, keepdim=True)
    std = train_x.std(dim=0, keepdim=True, unbiased=False).clamp_min(1e-6)
    train_std = (train_x - mean) / std
    return train_std, (val_x - mean) / std, mean, std
