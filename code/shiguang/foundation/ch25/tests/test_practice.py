from __future__ import annotations

import numpy as np
import pytest

from practice import (
    bootstrap_ci,
    coverage_simulation,
    normal_ci,
    proportion_se,
    relative_lift,
    risk_difference_ci,
    simulate_ab,
    summarize_ab,
    two_proportion_ztest,
    wilson_ci,
)


@pytest.mark.skip(reason="TODO: 填完 proportion_se 后去掉 skip")
def test_proportion_se() -> None:
    assert proportion_se(32, 44) == pytest.approx(0.06714, abs=1e-4)


@pytest.mark.skip(reason="TODO: 填完 normal_ci 后去掉 skip")
def test_normal_ci() -> None:
    low, high = normal_ci(32, 44)
    assert low == pytest.approx(0.5957, abs=1e-3)
    assert high == pytest.approx(0.8589, abs=1e-3)


@pytest.mark.skip(reason="TODO: 填完 wilson_ci 后去掉 skip")
def test_wilson_ci() -> None:
    low, high = wilson_ci(32, 44)
    assert low == pytest.approx(0.5815, abs=1e-3)
    assert high == pytest.approx(0.8365, abs=1e-3)


@pytest.mark.skip(reason="TODO: 填完 two_proportion_ztest 后去掉 skip")
def test_two_proportion_ztest() -> None:
    result = two_proportion_ztest(16, 20, 28, 36)
    assert result["p_value"] == pytest.approx(0.8460, abs=1e-3)


@pytest.mark.skip(reason="TODO: 填完 risk_difference_ci 后去掉 skip")
def test_risk_difference_ci() -> None:
    low, high = risk_difference_ci(16, 20, 28, 36)
    assert low == pytest.approx(-0.1995, abs=1e-3)
    assert high == pytest.approx(0.2440, abs=1e-3)


@pytest.mark.skip(reason="TODO: 填完 relative_lift 后去掉 skip")
def test_relative_lift() -> None:
    assert relative_lift(0.125, 0.10) == pytest.approx(0.25)


@pytest.mark.skip(reason="TODO: 填完 coverage_simulation 后去掉 skip")
def test_coverage_simulation() -> None:
    coverage = coverage_simulation(0.5, 100, trials=300, seed=42)
    assert 0.85 <= coverage <= 0.99


@pytest.mark.skip(reason="TODO: 填完 bootstrap_ci 后去掉 skip")
def test_bootstrap_ci() -> None:
    low, high = bootstrap_ci([1.0, 2.0, 3.0, 4.0], n_resamples=300, seed=42)
    assert low < 2.5 < high


@pytest.mark.skip(reason="TODO: 填完 simulate_ab 后去掉 skip")
def test_simulate_ab() -> None:
    control, treatment = simulate_ab(n_per_arm=200, seed=42)
    assert control.size == treatment.size == 200
    assert set(np.unique(control)).issubset({0, 1})
    assert set(np.unique(treatment)).issubset({0, 1})


@pytest.mark.skip(reason="TODO: 填完 summarize_ab 后去掉 skip")
def test_summarize_ab() -> None:
    result = summarize_ab([0] * 90 + [1] * 10, [0] * 87 + [1] * 13)
    assert result["p_control"] == pytest.approx(0.10)
    assert result["p_treatment"] == pytest.approx(0.13)
    assert result["diff"] == pytest.approx(0.03)
    assert result["ci_low"] < result["diff"] < result["ci_high"]
