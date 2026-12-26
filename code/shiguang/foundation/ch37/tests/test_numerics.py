from __future__ import annotations

import numpy as np
import pytest
from nn_numpy import bce_loss, sigmoid


def test_sigmoid_no_overflow() -> None:
    values = sigmoid(np.array([-1e6, 1e6]))
    assert np.all(np.isfinite(values))
    assert values[0] == pytest.approx(0.0, abs=1e-12)
    assert values[1] == pytest.approx(1.0, abs=1e-12)


def test_bce_clips_extremes() -> None:
    assert np.isfinite(bce_loss(np.array([[1.0]]), np.array([[0.0]])))
    assert np.isfinite(bce_loss(np.array([[0.0]]), np.array([[1.0]])))
    assert bce_loss(np.array([[1.0]]), np.array([[1.0]])) == pytest.approx(0.0, abs=1e-9)
    assert bce_loss(np.array([[0.0]]), np.array([[0.0]])) == pytest.approx(0.0, abs=1e-9)
