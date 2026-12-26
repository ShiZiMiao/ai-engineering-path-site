from __future__ import annotations

import numpy as np
from data import xor_data
from nn_numpy import hand_params, predict, train


def test_train_reaches_xor() -> None:
    x, y = xor_data()
    params, losses = train(x, y, epochs=10_000, lr=0.5, seed=7)
    assert np.isfinite(losses[-1])
    assert losses[-1] < 0.01
    assert np.array_equal(predict(params, x), y.astype(int))


def test_hand_params_solve_xor() -> None:
    x, y = xor_data()
    pred = predict(hand_params(), x)
    assert np.array_equal(pred, y.astype(int))
