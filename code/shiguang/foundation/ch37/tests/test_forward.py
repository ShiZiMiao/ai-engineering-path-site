from __future__ import annotations

import numpy as np
import pytest
from nn_numpy import forward, hand_params, sigmoid


def test_sigmoid_known_values() -> None:
    assert sigmoid(np.array([0.0]))[0] == pytest.approx(0.5)
    values = sigmoid(np.array([-1000.0, -1.0, 0.0, 1.0, 1000.0]))
    assert np.all(np.isfinite(values))
    assert np.all((values >= 0.0) & (values <= 1.0))
    assert values[1] < values[2] < values[3]


def test_forward_shapes() -> None:
    params = hand_params()
    x = np.array([[0.0, 1.0], [1.0, 1.0]])
    a2, cache = forward(params, x)
    assert a2.shape == (2, 1)
    assert cache["z1"].shape == (2, 2)
    assert cache["a1"].shape == (2, 2)
    assert cache["z2"].shape == (2, 1)
    assert cache["a2"].shape == (2, 1)


def test_hand_forward_single_point() -> None:
    params = hand_params()
    a2, cache = forward(params, np.array([[0.0, 1.0]]))
    assert cache["z1"][0, 0] == pytest.approx(2.0)
    assert cache["z1"][0, 1] == pytest.approx(2.0)
    assert cache["a1"][0, 0] == pytest.approx(0.880797, abs=1e-6)
    assert cache["z2"][0, 0] == pytest.approx(1.046377, abs=1e-6)
    assert a2[0, 0] == pytest.approx(0.7401, abs=1e-3)
