from __future__ import annotations

import math

import pytest

from inference import (
    binomtest_crosscheck,
    chi_square_crosscheck,
    coverage_simulation,
    exact_coverage,
    fisher_crosscheck,
    mean_ci_t,
    normal_ci,
    odds_ratio,
    proportion_se,
    relative_lift,
    risk_difference_ci,
    ttest_1samp_crosscheck,
    two_proportion_ztest,
    wilson_ci,
)


def test_proportion_se() -> None:
    assert proportion_se(32, 44) == pytest.approx(0.06714, abs=1e-4)
    assert proportion_se(0, 10) == 0.0
    assert proportion_se(10, 10) == 0.0


def test_normal_ci() -> None:
    low, high = normal_ci(32, 44)
    assert low == pytest.approx(0.5957, abs=1e-3)
    assert high == pytest.approx(0.8589, abs=1e-3)
    assert low < 32 / 44 < high


def test_wilson_ci() -> None:
    low, high = wilson_ci(32, 44)
    assert low == pytest.approx(0.5815, abs=1e-3)
    assert high == pytest.approx(0.8365, abs=1e-3)
    assert low < 32 / 44 < high


def test_two_proportion_ztest() -> None:
    result = two_proportion_ztest(16, 20, 28, 36)
    assert result["diff"] == pytest.approx(0.02222, abs=1e-4)
    assert result["pooled"] == pytest.approx(44 / 56)
    assert result["pooled_se"] == pytest.approx(0.1144, abs=1e-3)
    assert result["z"] == pytest.approx(0.1942, abs=1e-3)
    assert result["p_value"] == pytest.approx(0.8460, abs=1e-3)


def test_risk_difference_ci() -> None:
    result = risk_difference_ci(16, 20, 28, 36)
    assert result["diff"] == pytest.approx(0.02222, abs=1e-4)
    assert result["low"] == pytest.approx(-0.1995, abs=1e-3)
    assert result["high"] == pytest.approx(0.2440, abs=1e-3)


def test_relative_lift() -> None:
    assert relative_lift(0.8, 28 / 36) == pytest.approx(0.02857, abs=1e-4)
    assert relative_lift(0.125, 0.10) == pytest.approx(0.25)
    with pytest.raises(ValueError):
        relative_lift(0.1, 0.0)


def test_odds_ratio() -> None:
    assert odds_ratio(16, 4, 28, 8) == pytest.approx(8 / 7)
    with pytest.raises(ValueError):
        odds_ratio(0, 1, 1, 1)
    assert odds_ratio(0, 1, 1, 1, correction=0.5) == pytest.approx(1 / 3)


def test_mean_ci_t() -> None:
    result = mean_ci_t([1.0, 2.0, 3.0, 4.0])
    assert result["mean"] == pytest.approx(2.5)
    assert result["se"] == pytest.approx(math.sqrt(5 / 3) / 2)
    assert result["low"] < 2.5 < result["high"]
    assert result["df"] == 3.0


def test_coverage_simulation() -> None:
    result = coverage_simulation(0.5, n=100, trials=500, seed=42)
    assert 0.85 <= result["coverage"] <= 0.99
    assert result["cover_count"] <= result["trials"]


def test_exact_coverage() -> None:
    assert exact_coverage(32 / 44, 44, method="normal") == pytest.approx(0.9248, abs=1e-3)
    assert exact_coverage(32 / 44, 44, method="wilson") == pytest.approx(0.9395, abs=1e-3)
    with pytest.raises(ValueError):
        exact_coverage(0.5, 44, method="bad")


def test_crosschecks() -> None:
    table = [[16, 4], [28, 8]]
    chi = chi_square_crosscheck(table)
    assert chi["min_expected"] == pytest.approx(4.2857, abs=1e-3)
    assert chi["p_value"] == pytest.approx(0.8460, abs=1e-3)
    assert 0.0 <= fisher_crosscheck(table) <= 1.0
    exact = binomtest_crosscheck(32, 44, p=0.5)
    assert 0.0 < exact["p_value"] < 0.01
    t_result = ttest_1samp_crosscheck([1.0, 2.0, 3.0, 4.0], 2.5)
    assert t_result["statistic"] == pytest.approx(0.0)
    assert t_result["p_value"] == pytest.approx(1.0)


def test_invalid_inputs() -> None:
    with pytest.raises(ValueError):
        proportion_se(1, 0)
    with pytest.raises(ValueError):
        normal_ci(5, 4)
    with pytest.raises(ValueError):
        wilson_ci(5, 4)
    with pytest.raises(ValueError):
        normal_ci(1, 10, confidence=1.0)
    with pytest.raises(ValueError):
        two_proportion_ztest(0, 10, 0, 10)
    with pytest.raises(ValueError):
        mean_ci_t([1.0])
    with pytest.raises(ValueError):
        coverage_simulation(0.5, n=0)
    with pytest.raises(ValueError):
        chi_square_crosscheck([[1, 2, 3], [4, 5, 6]])
