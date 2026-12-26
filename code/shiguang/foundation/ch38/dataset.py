"""第 2 章数据管道：自定义 Dataset 与 DataLoader。

PointDataset 把 NumPy 数组转成 float32 张量；DataLoader 负责按 batch 取样、
打乱训练集、把样本堆成 (B, 2) 与 (B, 1)。本章只用默认 collate，
不展开变长序列或自定义 collate。
"""

from __future__ import annotations

import numpy as np
import torch
from data import load_data, split_train_val
from torch import Tensor
from torch.utils.data import DataLoader, Dataset


class PointDataset(Dataset):
    """二维点数据集：每个样本返回 (x[2], y[1])，都是 float32 张量。"""

    def __init__(self, x: np.ndarray, y: np.ndarray) -> None:
        if x.shape[0] != y.shape[0]:
            raise ValueError("x 与 y 的样本数不一致")
        self.x = torch.as_tensor(x, dtype=torch.float32)
        self.y = torch.as_tensor(y, dtype=torch.float32)
        if self.y.ndim == 1:
            self.y = self.y.reshape(-1, 1)

    def __len__(self) -> int:
        return int(self.x.shape[0])

    def __getitem__(self, index: int) -> tuple[Tensor, Tensor]:
        return self.x[index], self.y[index]


def make_datasets(
    data: str,
    val_ratio: float = 0.2,
    seed: int = 7,
) -> tuple[PointDataset, PointDataset | None]:
    """返回训练集与验证集；XOR 只有 4 点，不做验证集。"""
    x, y = load_data(data)
    if data == "xor":
        return PointDataset(x, y), None

    x_train, y_train, x_val, y_val = split_train_val(x, y, val_ratio, seed)
    return PointDataset(x_train, y_train), PointDataset(x_val, y_val)


def make_loaders(
    data: str,
    batch_size: int = 32,
    val_ratio: float = 0.2,
    seed: int = 7,
) -> tuple[DataLoader, DataLoader | None]:
    """构造训练/验证 DataLoader；训练集 shuffle，验证集不打乱。"""
    if batch_size < 1:
        raise ValueError("batch_size 必须 >= 1")

    train_ds, val_ds = make_datasets(data, val_ratio=val_ratio, seed=seed)
    generator = torch.Generator().manual_seed(seed)
    train_loader = DataLoader(
        train_ds,
        batch_size=batch_size,
        shuffle=True,
        drop_last=False,
        generator=generator,
    )
    val_loader = None
    if val_ds is not None:
        val_loader = DataLoader(
            val_ds,
            batch_size=batch_size,
            shuffle=False,
            drop_last=False,
        )
    return train_loader, val_loader
