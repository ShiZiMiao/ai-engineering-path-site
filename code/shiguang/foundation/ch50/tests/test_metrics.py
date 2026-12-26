"""Checks for Wilson intervals, paired differences and Cohen's kappa."""

from __future__ import annotations

import math

import evaldata
import metrics


def test_wilson_known_interval() -> None:
    low, high = metrics.wilson_ci(32, 44)
    assert math.isclose(low, 0.5815, abs_tol=0.01)
    assert math.isclose(high, 0.8365, abs_tol=0.01)


def test_wilson_edge_cases() -> None:
    assert metrics.wilson_ci(0, 0) == (0.0, 1.0)
    low, high = metrics.wilson_ci(0, 30)
    assert low == 0.0
    assert 0.0 < high < 0.2


def test_paired_diff_known_values() -> None:
    diff, se, low, high = metrics.paired_diff_ci(10, 30, 240)
    assert math.isclose(diff, 20 / 240, abs_tol=1e-9)
    assert math.isclose(se, 0.0258, abs_tol=0.001)
    assert math.isclose(low, 0.0327, abs_tol=0.002)
    assert math.isclose(high, 0.1339, abs_tol=0.002)


def test_kappa_perfect_agreement_and_chance() -> None:
    observed, expected, kappa = metrics.cohen_kappa(
        ["v1", "v2", "tie", "v1"], ["v1", "v2", "tie", "v1"]
    )
    assert observed == 1.0
    assert expected == 0.375
    assert math.isclose(kappa, 1.0)

    observed, expected, kappa = metrics.cohen_kappa(
        ["v1", "v1", "v2", "v2"], ["v1", "v2", "v1", "v2"]
    )
    assert observed == 0.5
    assert expected == 0.5
    assert kappa == 0.0


def test_metric_row_allows_instruction_numbers() -> None:
    item = evaldata.build_items(count=4, seed=2071)[0]
    output = f"标题：{item.condition}{item.noun}，{item.points[0]}，20 字"
    row = metrics.metric_row(
        item,
        output,
        {"format": 0.2, "fact": 0.4, "length": 0.2, "coverage": 0.2},
    )
    assert row["fact"] is True
