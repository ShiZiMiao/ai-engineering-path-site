from __future__ import annotations

import pytest

from resampling import bootstrap_ci, permutation_test


def test_bootstrap_ci() -> None:
    result = bootstrap_ci([1.0, 2.0, 3.0, 4.0], n_resamples=500, seed=42)
    assert result["n"] == 4
    assert result["observed"] == pytest.approx(2.5)
    assert result["low"] < 2.5 < result["high"]


def test_bootstrap_reproducible() -> None:
    first = bootstrap_ci([1.0, 2.0, 3.0, 4.0], n_resamples=200, seed=7)
    second = bootstrap_ci([1.0, 2.0, 3.0, 4.0], n_resamples=200, seed=7)
    assert first == second


def test_permutation_test() -> None:
    first = [1] * 80 + [0] * 20
    second = [1] * 20 + [0] * 80
    result = permutation_test(first, second, n_resamples=500, seed=42)
    assert result["observed_diff"] == pytest.approx(0.60)
    assert result["p_value"] < 0.01


def test_permutation_reproducible() -> None:
    first = [1, 1, 0, 1, 0]
    second = [0, 0, 1, 0, 0]
    a = permutation_test(first, second, n_resamples=100, seed=7)
    b = permutation_test(first, second, n_resamples=100, seed=7)
    assert a == b


def test_invalid_inputs() -> None:
    with pytest.raises(ValueError):
        bootstrap_ci([])
    with pytest.raises(ValueError):
        bootstrap_ci([1.0], n_resamples=0)
    with pytest.raises(ValueError):
        permutation_test([], [1.0])
    with pytest.raises(ValueError):
        permutation_test([1.0], [2.0], n_resamples=0)
