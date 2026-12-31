"""数据形状、标签与分层切分测试。"""

from __future__ import annotations

import numpy as np
from data import moons_data, split_train_val, xor_data


def test_xor_shapes() -> None:
    x, y = xor_data()
    assert x.shape == (4, 2)
    assert y.shape == (4, 1)
    assert x.dtype == np.float64
    assert y.dtype == np.float64


def test_moons_shapes_and_balance() -> None:
    x, y = moons_data(n=300, seed=411)
    assert x.shape == (300, 2)
    assert y.shape == (300, 1)
    assert int(y.sum()) == 150
    assert set(np.unique(y).tolist()) == {0.0, 1.0}


def test_moons_deterministic() -> None:
    x1, y1 = moons_data(n=40, seed=411)
    x2, y2 = moons_data(n=40, seed=411)
    np.testing.assert_array_equal(x1, x2)
    np.testing.assert_array_equal(y1, y2)


def test_split_sizes_and_balance() -> None:
    x, y = moons_data(n=300, seed=411)
    x_train, y_train, x_val, y_val = split_train_val(x, y, val_ratio=0.2, seed=7)
    assert x_train.shape == (240, 2)
    assert y_train.shape == (240, 1)
    assert x_val.shape == (60, 2)
    assert y_val.shape == (60, 1)
    assert int(y_train.sum()) == 120
    assert int(y_val.sum()) == 30


def test_split_no_overlap_and_deterministic() -> None:
    x, y = moons_data(n=40, seed=411)
    first = split_train_val(x, y, val_ratio=0.25, seed=7)
    second = split_train_val(x, y, val_ratio=0.25, seed=7)
    for a, b in zip(first, second):
        np.testing.assert_array_equal(a, b)

    x_train, _, x_val, _ = first
    train_rows = {tuple(row) for row in x_train.tolist()}
    val_rows = {tuple(row) for row in x_val.tolist()}
    assert train_rows.isdisjoint(val_rows)
