from __future__ import annotations

import pytest

from pricing import (
    BASE_PRICE,
    TARGET_PRICE,
    markup,
    optimal_k,
    pricing_grad_raw,
    pricing_grad_scaled,
    pricing_loss_raw,
    pricing_loss_scaled,
    pricing_summary,
)


def test_pricing_constants() -> None:
    assert BASE_PRICE == 260.0
    assert TARGET_PRICE == 280.0
    assert optimal_k() == pytest.approx(280.0 / 260.0)
    assert markup() == pytest.approx(20.0 / 260.0)


def test_pricing_raw_loss() -> None:
    assert pricing_loss_raw(1.0) == pytest.approx(400.0)
    assert pricing_grad_raw(1.0) == pytest.approx(-10400.0)
    assert pricing_loss_raw(optimal_k()) == pytest.approx(0.0, abs=1e-9)


def test_pricing_scaled_loss() -> None:
    assert pricing_loss_scaled(1.0) == pytest.approx(400.0 / 260.0**2)
    assert pricing_grad_scaled(1.0) == pytest.approx(-40.0 / 260.0)
    assert pricing_loss_scaled(optimal_k()) == pytest.approx(0.0, abs=1e-15)


def test_pricing_summary() -> None:
    summary = pricing_summary(1.0)
    assert summary["k"] == 1.0
    assert summary["raw_loss"] == pytest.approx(400.0)
    assert summary["raw_grad"] == pytest.approx(-10400.0)
    assert summary["scaled_loss"] == pytest.approx(400.0 / 260.0**2)
    assert summary["optimal_k"] == pytest.approx(280.0 / 260.0)
