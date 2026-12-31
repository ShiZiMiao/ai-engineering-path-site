"""C7 练习测试：默认逐条 skip，填完 practice.py 后变绿。"""

from __future__ import annotations

import pytest

import practice


def _check(fn, *args):
    try:
        return fn(*args)
    except NotImplementedError:
        pytest.skip("practice TODO 未实现")


def test_model_state_gb() -> None:
    assert _check(practice.model_state_gb, 7e9, 16, 3, 8) == pytest.approx(14.0)


def test_activation_gb() -> None:
    val = _check(practice.activation_gb, 1, 2048, 4096, 32, 2, 2.0)
    assert val == pytest.approx(1.073741824)


def test_global_batch_size() -> None:
    assert _check(practice.global_batch_size, 2, 4, 8) == 64


def test_bubble() -> None:
    assert _check(practice.bubble, 4, 4) == pytest.approx(3 / 7)
