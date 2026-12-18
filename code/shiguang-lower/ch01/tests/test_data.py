from __future__ import annotations

import numpy as np
import pytest
from data import MOONS_SEED, moons_data, xor_data


def test_xor_shape_and_values() -> None:
    x, y = xor_data()
    assert x.shape == (4, 2)
    assert y.shape == (4, 1)
    assert np.array_equal(x, np.array([[0.0, 0.0], [0.0, 1.0], [1.0, 0.0], [1.0, 1.0]]))
    assert np.array_equal(y.ravel(), np.array([0.0, 1.0, 1.0, 0.0]))


def test_moons_shape_labels_deterministic() -> None:
    x1, y1 = moons_data(seed=MOONS_SEED)
    x2, y2 = moons_data(seed=MOONS_SEED)
    assert x1.shape == (300, 2)
    assert y1.shape == (300, 1)
    assert np.array_equal(x1, x2)
    assert np.array_equal(y1, y2)
    assert set(np.unique(y1).tolist()) == {0.0, 1.0}
    assert int((y1 == 1.0).sum()) == 150


def test_moons_rejects_invalid_n() -> None:
    with pytest.raises(ValueError):
        moons_data(n=301)
    with pytest.raises(ValueError):
        moons_data(n=2)
