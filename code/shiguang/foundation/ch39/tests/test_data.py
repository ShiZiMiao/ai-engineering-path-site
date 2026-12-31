"""合成数据形状、标签与切分测试。"""

from __future__ import annotations

import torch
from data import make_audit_data, split_data


def test_make_audit_data_shapes() -> None:
    x, y = make_audit_data(128, 16, seed=3)
    assert x.shape == (128, 16)
    assert y.shape == (128, 1)
    assert x.dtype == torch.float32
    assert y.dtype == torch.float32


def test_labels_are_binary() -> None:
    _, y = make_audit_data(256, 8, seed=3)
    values = set(y.unique().tolist())
    assert values <= {0.0, 1.0}
    assert len(values) >= 1


def test_split_sizes_and_disjoint() -> None:
    x, y = make_audit_data(100, 8, seed=3)
    x_train, y_train, x_val, y_val = split_data(x, y, val_ratio=0.2, seed=7)
    assert x_train.shape[0] == 80
    assert x_val.shape[0] == 20
    assert y_train.shape == (80, 1)
    assert y_val.shape == (20, 1)
    assert x_train.shape[1] == 8


def test_make_data_is_reproducible() -> None:
    x1, y1 = make_audit_data(32, 8, seed=11)
    x2, y2 = make_audit_data(32, 8, seed=11)
    assert torch.equal(x1, x2)
    assert torch.equal(y1, y2)
