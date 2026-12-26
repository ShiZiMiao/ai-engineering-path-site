"""practice.py 默认逐条 skip；填完一个 TODO 再删对应 skip。"""

from __future__ import annotations

import math

import pytest

import practice


def test_woe_value() -> None:
    pytest.skip("TODO 1")
    assert abs(practice.woe_value(0.2, 0.1) - math.log(2.0)) < 1e-9
    assert practice.woe_value(0.0, 0.5) < 0


def test_psi_value() -> None:
    pytest.skip("TODO 2")
    assert abs(practice.psi_value([0.5, 0.5], [0.5, 0.5])) < 1e-9
    assert practice.psi_value([0.5, 0.5], [0.7, 0.3]) > 0


def test_ring_score_quick() -> None:
    pytest.skip("TODO 3")
    assert abs(practice.ring_score_quick(1.0, 0.0, 1.0)) < 1e-9
    assert abs(practice.ring_score_quick(4.0, 3.0, 6.0) - 1.0) < 1e-9
    assert practice.ring_score_quick(2.0, 1.0, 3.0) <= 1.0
    # 与 graph.ring_score 同口径：团伙实际 device_share=12, shared_neighbors=10, cc_size=12
    expected = 0.35 * 1.0 + 0.4 * 1.0 + 0.25 * 1.0
    assert abs(practice.ring_score_quick(12.0, 10.0, 12.0) - expected) < 1e-9


def test_threshold_cost() -> None:
    pytest.skip("TODO 4")
    assert abs(practice.threshold_cost(2, 3, 5.0, 1.0) - 13.0) < 1e-9


def test_reweight_approved() -> None:
    pytest.skip("TODO 5")
    assert abs(practice.reweight_approved(0.5) - 2.0) < 1e-9
    assert abs(practice.reweight_approved(0.0) - 1.0) < 1e-9
