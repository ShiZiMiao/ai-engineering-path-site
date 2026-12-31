from __future__ import annotations

import math

import pytest

from probability import (
    bayes,
    bernoulli_pmf,
    binomial_pmf,
    conditional_probability,
    expected_value,
    normal_pdf,
    std,
    variance,
)


def test_bernoulli_pmf() -> None:
    assert bernoulli_pmf(0, 0.2) == pytest.approx(0.8)
    assert bernoulli_pmf(1, 0.2) == pytest.approx(0.2)
    assert bernoulli_pmf(0, 0.2) + bernoulli_pmf(1, 0.2) == pytest.approx(1.0)


def test_binomial_pmf_sum() -> None:
    n, p = 44, 32 / 44
    assert sum(binomial_pmf(k, n, p) for k in range(n + 1)) == pytest.approx(1.0)
    assert binomial_pmf(32, n, p) == pytest.approx(0.135, abs=0.01)


def test_expected_value_and_variance() -> None:
    die = [1, 2, 3, 4, 5, 6]
    weights = [1 / 6] * 6
    assert expected_value(die, weights) == pytest.approx(3.5)
    assert variance(die, weights) == pytest.approx(35 / 12)
    p = 32 / 44
    assert expected_value([0, 1], [1 - p, p]) == pytest.approx(p)
    assert variance([0, 1], [1 - p, p]) == pytest.approx(p * (1 - p))


def test_ddof() -> None:
    values = [1.0, 2.0, 3.0, 4.0]
    assert variance(values, ddof=0) == pytest.approx(1.25)
    assert variance(values, ddof=1) == pytest.approx(5 / 3)
    assert std(values, ddof=1) == pytest.approx(math.sqrt(5 / 3))


def test_conditional_probability() -> None:
    assert conditional_probability(16, 20) == pytest.approx(0.8)
    assert conditional_probability(16, 44) == pytest.approx(16 / 44)


def test_bayes() -> None:
    assert bayes(0.01, 0.90, 0.05) == pytest.approx(90 / 585)
    assert bayes(0.10, 0.90, 0.05) == pytest.approx(900 / 1350)


def test_normal_pdf() -> None:
    assert normal_pdf(0.0, 0.0, 1.0) == pytest.approx(1 / math.sqrt(2 * math.pi))


def test_invalid_probabilities() -> None:
    with pytest.raises(ValueError):
        bernoulli_pmf(2, 0.5)
    with pytest.raises(ValueError):
        bernoulli_pmf(1, 1.2)
    with pytest.raises(ValueError):
        conditional_probability(3, 2)
    with pytest.raises(ValueError):
        conditional_probability(1, 0)
