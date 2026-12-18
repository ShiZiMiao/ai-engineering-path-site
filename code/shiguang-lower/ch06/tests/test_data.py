"""数据与 DataLoader 的软件测试：形状、标签、切分、增强开关。"""

from __future__ import annotations

import numpy as np
import torch
from data import CLASS_NAMES, ImageDataset, make_dataset, make_image, make_loaders, make_splits


def test_make_image_shape_and_range() -> None:
    image = make_image(0, np.random.default_rng(0))
    assert image.shape == (32, 32, 3)
    assert image.dtype == np.float32
    assert float(image.min()) >= 0.0
    assert float(image.max()) <= 1.0


def test_make_dataset_is_balanced() -> None:
    x, y = make_dataset(n_per_class=2, seed=3)
    assert x.shape == (6, 3, 32, 32)
    assert x.dtype == torch.float32
    assert y.dtype == torch.long
    counts = torch.bincount(y, minlength=len(CLASS_NAMES))
    assert counts.tolist() == [2, 2, 2]


def test_splits_are_stratified_and_disjoint() -> None:
    (x_train, y_train), (x_val, y_val), (x_test, y_test) = make_splits(
        n_per_class=10,
        train_per_class=6,
        val_per_class=2,
        test_per_class=2,
        data_seed=1,
        split_seed=2,
    )
    assert x_train.shape == (18, 3, 32, 32)
    assert x_val.shape == (6, 3, 32, 32)
    assert x_test.shape == (6, 3, 32, 32)
    assert torch.bincount(y_train, minlength=3).tolist() == [6, 6, 6]
    assert torch.bincount(y_val, minlength=3).tolist() == [2, 2, 2]
    assert torch.bincount(y_test, minlength=3).tolist() == [2, 2, 2]

    # 同一张图不应同时出现在两个切分里（用第一张图的字节和做粗查）。
    fingerprints = [
        {image.numpy().tobytes() for image in split} for split in (x_train, x_val, x_test)
    ]
    assert fingerprints[0].isdisjoint(fingerprints[1])
    assert fingerprints[0].isdisjoint(fingerprints[2])
    assert fingerprints[1].isdisjoint(fingerprints[2])


def test_image_dataset_augment_switch() -> None:
    x, y = make_dataset(n_per_class=1, seed=4)
    plain = ImageDataset(x, y, augment="none")
    original, label = plain[0]
    assert torch.equal(original, x[0])
    assert int(label) == int(y[0])

    augmented = ImageDataset(x, y, augment="basic", seed=5)
    image, _ = augmented[0]
    assert image.shape == (3, 32, 32)
    assert float(image.min()) >= 0.0
    assert float(image.max()) <= 1.0


def test_make_loaders_batch_shapes() -> None:
    train, val, test = make_loaders(
        batch_size=4,
        n_per_class=6,
        train_per_class=4,
        val_per_class=1,
        test_per_class=1,
        seed=7,
        data_seed=7,
        split_seed=8,
    )
    xb, yb = next(iter(train))
    assert xb.shape[1:] == (3, 32, 32)
    assert yb.shape[0] == xb.shape[0]
    assert len(val.dataset) == 3
    assert len(test.dataset) == 3
