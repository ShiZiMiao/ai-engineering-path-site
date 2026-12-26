"""合成数据形状、切分、标准化与故障注入测试（CPU）。"""

from __future__ import annotations

import torch
from data import (
    inject_label_nan,
    inject_nan,
    make_debug_data,
    permute_labels,
    split_data,
    standardize,
    take_balanced_batch,
)


def test_make_debug_data_shapes() -> None:
    x, y = make_debug_data(128, 8, seed=3)
    assert x.shape == (128, 8)
    assert y.shape == (128, 1)
    assert x.dtype == torch.float32
    assert y.dtype == torch.float32


def test_labels_are_binary_and_balanced() -> None:
    _, y = make_debug_data(128, 8, seed=3)
    assert set(y.unique().tolist()) == {0.0, 1.0}
    assert abs(float(y.mean()) - 0.5) < 1e-6


def test_make_debug_data_is_reproducible() -> None:
    x1, y1 = make_debug_data(64, 8, seed=11)
    x2, y2 = make_debug_data(64, 8, seed=11)
    assert torch.equal(x1, x2)
    assert torch.equal(y1, y2)


def test_split_sizes_and_disjoint() -> None:
    x, y = make_debug_data(100, 8, seed=3)
    x_train, y_train, x_val, y_val = split_data(x, y, val_ratio=0.2, seed=7)
    assert x_train.shape == (80, 8)
    assert x_val.shape == (20, 8)
    assert y_train.shape == (80, 1)
    assert y_val.shape == (20, 1)


def test_standardize_uses_train_stats() -> None:
    x_train, _, x_val, _ = split_data(*make_debug_data(100, 8, seed=3), seed=7)
    train_std, val_std, mean, std = standardize(x_train, x_val)
    assert abs(float(train_std.mean())) < 1e-5
    assert abs(float(train_std.std(unbiased=False).mean()) - 1.0) < 1e-5
    assert val_std.shape == x_val.shape
    assert mean.shape == (1, 8)
    assert std.shape == (1, 8)


def test_take_balanced_batch_has_both_classes() -> None:
    x, y = make_debug_data(64, 8, seed=3)
    xb, yb = take_balanced_batch(x, y, batch_size=16, seed=7)
    assert xb.shape == (16, 8)
    assert set(yb.unique().tolist()) == {0.0, 1.0}
    assert float(yb.mean()) == 0.5


def test_inject_nan_and_permute_labels() -> None:
    x, y = make_debug_data(32, 8, seed=3)
    x_bad = inject_nan(x, n_rows=4)
    assert torch.isnan(x_bad[:4, 0]).all()
    assert not torch.isnan(x_bad[4:, 0]).any()

    y_bad = inject_label_nan(y, n_rows=1)
    assert torch.isnan(y_bad[:1]).all()
    assert not torch.isnan(y_bad[1:]).any()

    y_perm = permute_labels(y, seed=5)
    assert y_perm.shape == y.shape
    assert not torch.equal(y_perm, y)
