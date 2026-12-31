import numpy as np
import pytest

import practice


def _check(fn):
    try:
        fn()
    except NotImplementedError as exc:
        pytest.skip(str(exc))


def test_todo1() -> None:
    def run() -> None:
        p = practice.cross_entropy_with_grad(np.array([0.0, 0.0]), 0)
        assert np.isclose(p[0], np.log(2.0))

    _check(run)


def test_todo2() -> None:
    def run() -> None:
        assert np.allclose(practice.eig_2x2_symmetric(3.0, 1.0, 3.0), [2.0, 4.0])

    _check(run)


def test_todo3() -> None:
    def run() -> None:
        assert np.isclose(practice.condition_number(np.array([[3.0, 1.0], [1.0, 3.0]])), 2.0)

    _check(run)


def test_todo4() -> None:
    def run() -> None:
        assert practice.is_convex_2d(np.array([[2.0, 0.0], [0.0, 10.0]]))
        assert not practice.is_convex_2d(np.array([[2.0, 0.0], [0.0, -2.0]]))

    _check(run)


def test_todo5() -> None:
    def run() -> None:
        assert np.isclose(practice.batch_gradient_std(76.0, 16), np.sqrt(76.0 / 16.0))

    _check(run)


def test_todo6() -> None:
    def run() -> None:
        s = practice.stable_softmax(np.array([1000.0, 1001.0, 1002.0]))
        assert np.isclose(s.sum(), 1.0)

    _check(run)


def test_todo7() -> None:
    def run() -> None:
        p = np.array([0.9, 0.05, 0.05])
        q = np.array([0.2, 0.4, 0.4])
        assert np.isclose(practice.kl_divergence(p, q), 1.1457, atol=1e-3)

    _check(run)


def test_todo8() -> None:
    def run() -> None:
        assert np.isclose(practice.lora_ratio(1024, 1024, 8), 1.0 / 64.0)

    _check(run)
