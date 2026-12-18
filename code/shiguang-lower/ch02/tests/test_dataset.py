"""Dataset/DataLoader 的形状与批次测试。"""

from __future__ import annotations

import torch
from dataset import make_datasets, make_loaders


def test_point_dataset_item() -> None:
    train_ds, _ = make_datasets("xor", seed=7)
    x, y = train_ds[0]
    assert x.shape == (2,)
    assert y.shape == (1,)
    assert x.dtype == torch.float32
    assert y.dtype == torch.float32
    assert len(train_ds) == 4


def test_xor_loader_one_batch() -> None:
    train_loader, val_loader = make_loaders("xor", batch_size=32, seed=7)
    assert val_loader is None
    assert len(train_loader.dataset) == 4
    assert len(train_loader) == 1
    xb, yb = next(iter(train_loader))
    assert xb.shape == (4, 2)
    assert yb.shape == (4, 1)


def test_moons_batch_counts() -> None:
    train_loader, val_loader = make_loaders("moons", batch_size=32, seed=7)
    assert train_loader is not None
    assert val_loader is not None
    assert len(train_loader.dataset) == 240
    assert len(train_loader) == 8
    assert len(val_loader.dataset) == 60
    assert len(val_loader) == 2

    train_batches = list(train_loader)
    assert train_batches[0][0].shape == (32, 2)
    assert train_batches[-1][0].shape == (16, 2)

    val_batches = list(val_loader)
    assert val_batches[0][0].shape == (32, 2)
    assert val_batches[-1][0].shape == (28, 2)


def test_shuffle_reproducible_with_generator() -> None:
    first, _ = make_loaders("moons", batch_size=32, seed=7)
    second, _ = make_loaders("moons", batch_size=32, seed=7)
    x1, _ = next(iter(first))
    x2, _ = next(iter(second))
    assert torch.equal(x1, x2)
