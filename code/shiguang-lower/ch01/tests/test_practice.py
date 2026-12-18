from __future__ import annotations

import numpy as np
import practice
import pytest
from data import xor_data
from nn_numpy import backward, forward, hand_params


def test_forward_todo() -> None:
    pytest.skip("做完 forward_todo 后删掉本行")
    params = hand_params()
    x, _ = xor_data()
    a2, cache = practice.forward_todo(params, x)
    ref_a2, ref_cache = forward(params, x)
    assert np.allclose(a2, ref_a2)
    for key in ("z1", "a1", "z2", "a2"):
        assert np.allclose(cache[key], ref_cache[key])


def test_backward_todo() -> None:
    pytest.skip("做完 backward_todo 后删掉本行")
    params = hand_params()
    x, y = xor_data()
    _, cache = forward(params, x)
    got = practice.backward_todo(params, cache, y)
    ref = backward(params, cache, y)
    for key in ("W1", "b1", "W2", "b2"):
        assert np.allclose(got[key], ref[key])


def test_loss_reading() -> None:
    pytest.skip("做完 loss_reading 后删掉本行")
    report = practice.loss_reading()
    assert {"initial_loss", "final_loss", "accuracy"} <= set(report)
    assert report["final_loss"] < report["initial_loss"]
    assert report["accuracy"] == pytest.approx(1.0)


def test_zero_init_report() -> None:
    pytest.skip("做完 zero_init_report 后删掉本行")
    report = practice.zero_init_report()
    assert report["final_loss"] == pytest.approx(0.6931, abs=1e-3)
    assert report["accuracy"] == pytest.approx(0.5)


def test_lr_report() -> None:
    pytest.skip("做完 lr_report 后删掉本行")
    report = practice.lr_report()
    assert report["final_loss"] > 0.1


def test_hidden_representation() -> None:
    pytest.skip("做完 hidden_representation 后删掉本行")
    params = hand_params()
    x, _ = xor_data()
    got = practice.hidden_representation(params, x)
    _, cache = forward(params, x)
    assert np.allclose(got, cache["a1"])
