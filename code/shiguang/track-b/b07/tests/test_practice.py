"""practice.py 默认逐条 skip；填完一个 TODO 再删对应 skip。"""

from __future__ import annotations

import math

import pytest

import practice


def test_ecpm_cpc() -> None:
    pytest.skip("TODO 1")
    assert abs(practice.ecpm_cpc(0.05, 1.0) - 50.0) < 1e-9
    assert abs(practice.ecpm_cpc(0.0, 2.0)) < 1e-9


def test_platt_transform() -> None:
    pytest.skip("TODO 2")
    assert abs(practice.platt_transform(0.5, 2.0, 0.0) - 0.5) < 1e-9
    raw = 0.2
    expected = 1.0 / (1.0 + math.exp(-(1.5 * math.log(raw / (1 - raw)) + 0.3)))
    assert abs(practice.platt_transform(raw, 1.5, 0.3) - expected) < 1e-9


def test_gsp_click_payment() -> None:
    pytest.skip("TODO 3")
    # 下一位 eCPM=30（0.03/次曝光），pCTR=0.05 → 每次点击 0.03/0.05=0.6，再加 0.01
    assert abs(practice.gsp_click_payment(30.0, 0.05) - 0.61) < 1e-9


def test_pacing_multiplier() -> None:
    pytest.skip("TODO 4")
    assert practice.pacing_multiplier(0.0, 10.0, 0.5) == 1.6
    assert practice.pacing_multiplier(9.9, 10.0, 0.1) == 0.25
    assert practice.pacing_multiplier(10.0, 10.0, 0.5) == 0.0
    assert practice.pacing_multiplier(0.0, 0.0, 0.5) == 0.0


def test_calibration_bin() -> None:
    pytest.skip("TODO 5")
    assert practice.calibration_bin(0.0, 10) == 0
    assert practice.calibration_bin(0.19, 10) == 1
    assert practice.calibration_bin(1.0, 10) == 9
