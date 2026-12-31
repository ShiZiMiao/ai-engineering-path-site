from __future__ import annotations

import numpy as np
import pytest
from split import split_indices


def test_120_split() -> None:
    train, val, test = split_indices(120, seed=42)
    assert (len(train), len(val), len(test)) == (72, 24, 24)
    union = np.concatenate([train, val, test])
    assert len(np.unique(union)) == 120
    assert np.array_equal(np.sort(union), np.arange(120))


def test_small_split_remainder_goes_to_train() -> None:
    train, val, test = split_indices(10, seed=42)
    assert (len(train), len(val), len(test)) == (6, 2, 2)


def test_seed_is_reproducible() -> None:
    first = split_indices(120, seed=42)
    second = split_indices(120, seed=42)
    for left, right in zip(first, second):
        assert np.array_equal(left, right)


def test_different_seed_changes_order() -> None:
    first, _, _ = split_indices(120, seed=42)
    second, _, _ = split_indices(120, seed=7)
    assert not np.array_equal(first, second)


def test_invalid_fractions() -> None:
    with pytest.raises(ValueError):
        split_indices(120, train_frac=0.0)
    with pytest.raises(ValueError):
        split_indices(120, train_frac=0.8, val_frac=0.3)
    with pytest.raises(ValueError):
        split_indices(2, train_frac=0.6, val_frac=0.2)
