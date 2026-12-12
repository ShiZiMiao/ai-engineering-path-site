from __future__ import annotations

import numpy as np
import pytest
from practice import (
    choose_degree,
    design_matrix,
    fit_degree,
    learning_curve,
    mse,
    shuffled_label_losses,
    split_indices,
    train_val_losses,
)


@pytest.mark.skip(reason="TODO")
def test_mse() -> None:
    assert mse(np.array([1.0, 3.0]), np.array([2.0, 3.0])) == pytest.approx(0.5)


@pytest.mark.skip(reason="TODO")
def test_split_indices() -> None:
    train, val, test = split_indices(120, seed=42)
    assert (len(train), len(val), len(test)) == (72, 24, 24)


@pytest.mark.skip(reason="TODO")
def test_design_matrix() -> None:
    matrix = design_matrix(np.array([0.0, 1.0]), 3)
    assert matrix.shape == (2, 4)
    assert np.allclose(matrix[:, 0], 1.0)


@pytest.mark.skip(reason="TODO")
def test_fit_degree() -> None:
    x = np.array([0.0, 1.0, 2.0, 3.0])
    y = 1.0 + 2.0 * x
    weights = fit_degree(x, y, 1)
    assert np.allclose(weights, [1.0, 2.0])


@pytest.mark.skip(reason="TODO")
def test_train_val_losses() -> None:
    x = np.array([0.0, 1.0, 2.0])
    y = 1.0 + 2.0 * x
    train_loss, val_loss = train_val_losses(x, y, x, y, 1)
    assert train_loss == pytest.approx(0.0)
    assert val_loss == pytest.approx(0.0)


@pytest.mark.skip(reason="TODO")
def test_choose_degree() -> None:
    assert choose_degree({0: (10.0, 10.0), 1: (5.0, 7.0), 9: (1.0, 20.0)}) == 1


@pytest.mark.skip(reason="TODO (L3)")
def test_learning_curve() -> None:
    x = np.linspace(0.0, 1.0, 20)
    y = 1.0 + 2.0 * x
    curve = learning_curve(x, y, x, y, 1, [5, 10, 20])
    assert [row[0] for row in curve] == [5, 10, 20]


@pytest.mark.skip(reason="TODO (L3)")
def test_shuffled_label_losses() -> None:
    x = np.linspace(0.0, 1.0, 20)
    y = 1.0 + 2.0 * x
    train_loss, val_loss = shuffled_label_losses(x[:10], y[:10], x[10:], y[10:], 9, seed=0)
    assert train_loss < 1e-6
    # 真实实验中 val 可能远高于方差；这里只要求“明显变差”，不写死具体量级。
    assert val_loss > 1e3
