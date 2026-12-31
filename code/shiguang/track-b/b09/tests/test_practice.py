"""practice.py 默认逐条 skip；填完一个 TODO 再删对应 skip。"""

from __future__ import annotations

import pytest

import practice
import stats


def test_required_sample_size_per_arm() -> None:
    pytest.skip("TODO 1")
    value = practice.required_sample_size_per_arm(0.10, 0.02)
    assert value == stats.required_sample_size_per_arm(0.10, 0.02)
    assert practice.required_sample_size_per_arm(0.10, 0.01) > value
    assert practice.required_sample_size_per_arm(0.10, 0.04, power=0.9) > practice.required_sample_size_per_arm(
        0.10, 0.04, power=0.8
    )


def test_srm_p_value() -> None:
    pytest.skip("TODO 2")
    balanced = practice.srm_p_value(1500, 1500)
    unbalanced = practice.srm_p_value(1200, 1800)
    assert 0.0 <= balanced <= 1.0 and 0.0 <= unbalanced <= 1.0
    assert balanced > 0.9 and unbalanced < 0.001
    assert abs(practice.srm_p_value(1500, 1500) - stats.srm_p_value([1500, 1500], [0.5, 0.5])) < 1e-12
    assert (
        abs(practice.srm_p_value(1500, 1500, expected_ratio=0.3) - stats.srm_p_value([1500, 1500], [0.7, 0.3])) < 1e-12
    )


def test_did_estimate() -> None:
    pytest.skip("TODO 3")
    assert abs(practice.did_estimate(0.1, 0.2, 0.1, 0.1) - 0.1) < 1e-12
    assert abs(practice.did_estimate(0.3, 0.4, 0.2, 0.35) - (-0.05)) < 1e-12
    assert abs(practice.did_estimate(0.5, 0.5, 0.5, 0.5)) < 1e-12


def test_guardrail_degraded() -> None:
    pytest.skip("TODO 4")
    assert practice.guardrail_degraded(0.03, 0.05) is True
    assert practice.guardrail_degraded(0.03, 0.032) is False
    assert practice.guardrail_degraded(0.05, 0.03) is False
    assert practice.guardrail_degraded(0.03, 0.04, margin=0.02) is False


def test_top_bin_observed_uplift() -> None:
    pytest.skip("TODO 5")
    assert abs(practice.top_bin_observed_uplift(10, 100, 30, 100) - 0.2) < 1e-12
    assert practice.top_bin_observed_uplift(0, 0, 1, 10) == 0.0
    assert abs(practice.top_bin_observed_uplift(5, 100, 5, 100)) < 1e-12
