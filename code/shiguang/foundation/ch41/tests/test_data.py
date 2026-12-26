"""数据生成、切分与标准化测试（CPU，小配置）。"""

from __future__ import annotations

import torch
from data import make_recipe_data, split_data, standardize


def test_data_shapes_and_label_noise() -> None:
    x_clean, y_clean = make_recipe_data(n_samples=64, in_dim=8, label_noise=0.0, seed=3)
    x_noisy, y_noisy = make_recipe_data(n_samples=64, in_dim=8, label_noise=0.25, seed=3)
    assert x_clean.shape == (64, 8)
    assert y_clean.shape == (64, 1)
    assert torch.equal(x_clean, x_noisy)
    changed = int((y_clean != y_noisy).sum().item())
    assert 4 <= changed <= 28


def test_split_has_both_classes() -> None:
    x, y = make_recipe_data(n_samples=64, in_dim=8, label_noise=0.0, seed=4)
    x_train, y_train, x_val, y_val = split_data(x, y, val_ratio=0.5, seed=2)
    assert x_train.shape[0] == 32
    assert x_val.shape[0] == 32
    assert set(torch.unique(y_train).tolist()) == {0.0, 1.0}
    assert set(torch.unique(y_val).tolist()) == {0.0, 1.0}


def test_standardize_uses_train_stats() -> None:
    x_train = torch.randn(64, 4) * 3.0 + 5.0
    x_val = torch.randn(32, 4) * 3.0 + 5.0
    train_std, val_std, mean, std = standardize(x_train, x_val)
    assert torch.allclose(train_std.mean(dim=0), torch.zeros(4), atol=1e-5)
    assert torch.allclose(train_std.std(dim=0, unbiased=False), torch.ones(4), atol=1e-5)
    assert mean.shape == (1, 4)
    assert std.shape == (1, 4)
    assert val_std.shape == x_val.shape
