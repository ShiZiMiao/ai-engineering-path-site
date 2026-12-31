"""第 4 章数据：8 维合成二分类，以及数据侧的故障注入。

这不是拾光集市的平台数据，也不对应真实字段。前 2 维是两月牙，后 6 维是
噪声；默认先切 train/val，再用 train 的均值/标准差做标准化。`no-scale`
故障会跳过标准化并把输入放大 1000 倍，`nan` 和 `misalign` 也在数据侧注入。
"""

from __future__ import annotations

import math

import torch
from torch import Tensor

DATA_SEED = 404
SPLIT_SEED = 7
NOISE = 0.10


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


def make_debug_data(
    n_samples: int = 1024,
    in_dim: int = 8,
    noise: float = NOISE,
    seed: int = DATA_SEED,
) -> tuple[Tensor, Tensor]:
    """生成 8 维合成二分类数据；前 2 维是两月牙，其余是噪声。"""
    if in_dim < 2:
        raise ValueError("in_dim 必须 >= 2")
    generator = torch.Generator().manual_seed(seed)
    points, labels = _make_moons(n_samples, noise, generator)
    if in_dim > 2:
        extra = torch.randn(n_samples, in_dim - 2, generator=generator) * 0.5
        points = torch.cat([points, extra], dim=1)
    return points.float(), labels.float()


def split_data(
    x: Tensor,
    y: Tensor,
    val_ratio: float = 0.2,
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


def take_balanced_batch(
    x: Tensor,
    y: Tensor,
    batch_size: int,
    seed: int = SPLIT_SEED,
) -> tuple[Tensor, Tensor]:
    """取一个 0/1 各半的固定 batch；避免排序切分后的单类 batch。"""
    if batch_size < 2 or batch_size % 2 != 0:
        raise ValueError("batch_size 必须是 >= 2 的偶数")
    labels = y.reshape(-1)
    half = batch_size // 2
    generator = torch.Generator().manual_seed(seed)
    picked: list[Tensor] = []
    for label in (0, 1):
        idx = torch.nonzero(labels == label, as_tuple=False).flatten()
        if idx.numel() < half:
            raise ValueError(f"类别 {label} 的样本不足 {half} 条")
        idx = idx[torch.randperm(idx.numel(), generator=generator)[:half]]
        picked.append(idx)
    order = torch.cat(picked)
    order = order[torch.randperm(order.numel(), generator=generator)]
    return x[order], y[order]


def standardize(
    train_x: Tensor,
    val_x: Tensor,
) -> tuple[Tensor, Tensor, Tensor, Tensor]:
    """用 train 的均值/标准差标准化；val 复用 train 的统计量。"""
    mean = train_x.mean(dim=0, keepdim=True)
    std = train_x.std(dim=0, keepdim=True, unbiased=False).clamp_min(1e-6)
    train_std = (train_x - mean) / std
    return train_std, (val_x - mean) / std, mean, std


def inject_nan(x: Tensor, n_rows: int = 64) -> Tensor:
    """把前 n_rows 行的第 0 列改成 NaN；用于数据层 NaN 故障。"""
    if n_rows < 1:
        raise ValueError("n_rows 必须 >= 1")
    out = x.clone()
    n = min(n_rows, out.shape[0])
    out[:n, 0] = float("nan")
    return out


def inject_label_nan(y: Tensor, n_rows: int = 1) -> Tensor:
    """把前 n_rows 个标签改成 NaN；用于标签侧 NaN 故障。"""
    if n_rows < 1:
        raise ValueError("n_rows 必须 >= 1")
    out = y.clone()
    n = min(n_rows, out.shape[0])
    out[:n] = float("nan")
    return out


def permute_labels(y: Tensor, seed: int = 99) -> Tensor:
    """独立打乱标签，制造 x/y 错位；用于数据层标签故障。"""
    generator = torch.Generator().manual_seed(seed)
    perm = torch.randperm(y.shape[0], generator=generator)
    return y[perm]
