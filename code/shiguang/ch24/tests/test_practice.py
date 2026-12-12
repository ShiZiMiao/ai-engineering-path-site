from __future__ import annotations

import pytest

from practice import (
    bayes,
    bernoulli_pmf,
    binomial_pmf,
    conditional_probability,
    expected_value,
    normal_pdf,
    std,
    variance,
)


@pytest.mark.skip(reason="TODO: 填完 bernoulli_pmf 后去掉 skip")
def test_bernoulli_pmf() -> None:
    assert bernoulli_pmf(1, 0.2) == pytest.approx(0.2)


@pytest.mark.skip(reason="TODO: 填完 binomial_pmf 后去掉 skip")
def test_binomial_pmf() -> None:
    assert binomial_pmf(32, 44, 32 / 44) == pytest.approx(0.134, abs=0.01)


@pytest.mark.skip(reason="TODO: 填完 normal_pdf 后去掉 skip")
def test_normal_pdf() -> None:
    assert normal_pdf(0.0, 0.0, 1.0) == pytest.approx(0.3989, abs=1e-4)


@pytest.mark.skip(reason="TODO: 填完 expected_value 后去掉 skip")
def test_expected_value() -> None:
    assert expected_value([0.0, 1.0], [0.2, 0.8]) == pytest.approx(0.8)


@pytest.mark.skip(reason="TODO: 填完 variance 后去掉 skip")
def test_variance() -> None:
    assert variance([0.0, 1.0], [0.2, 0.8]) == pytest.approx(0.16)


@pytest.mark.skip(reason="TODO: 填完 std 后去掉 skip")
def test_std() -> None:
    assert std([0.0, 1.0], [0.2, 0.8]) == pytest.approx(0.4)


@pytest.mark.skip(reason="TODO: 填完 conditional_probability 后去掉 skip")
def test_conditional_probability() -> None:
    assert conditional_probability(16, 20) == pytest.approx(0.8)


@pytest.mark.skip(reason="TODO: 填完 bayes 后去掉 skip")
def test_bayes() -> None:
    assert bayes(0.01, 0.90, 0.05) == pytest.approx(0.1538, abs=1e-4)
