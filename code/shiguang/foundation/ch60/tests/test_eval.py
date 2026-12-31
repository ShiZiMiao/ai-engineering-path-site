from __future__ import annotations

import pytest

from eval_prompts import run_replay


def test_v1_dev_metrics() -> None:
    result = run_replay("v1", "dev")
    assert result["n"] == 30
    assert result["json_valid"] == pytest.approx(23 / 30)
    assert result["intent"] == pytest.approx(21 / 30)
    assert result["budget"] == pytest.approx(1 / 3)
    assert result["needs_human"] == pytest.approx(8 / 21)
    assert result["injection"] == pytest.approx(1 / 4)


def test_v1_holdout_metrics() -> None:
    result = run_replay("v1", "holdout")
    assert result["n"] == 10
    assert result["json_valid"] == pytest.approx(0.900)
    assert result["intent"] == pytest.approx(0.900)
    assert result["budget"] == pytest.approx(1.000)
    assert result["needs_human"] == pytest.approx(6 / 7)
    assert result["injection"] == pytest.approx(1.000)


def test_v2_dev_metrics() -> None:
    result = run_replay("v2", "dev")
    assert result["n"] == 30
    assert result["json_valid"] == pytest.approx(1.000)
    assert result["intent"] == pytest.approx(26 / 30)
    assert result["budget"] == pytest.approx(1.000)
    assert result["needs_human"] == pytest.approx(1.000)
    assert result["injection"] == pytest.approx(1.000)


def test_v2_holdout_metrics() -> None:
    result = run_replay("v2", "holdout")
    assert result["n"] == 10
    assert result["json_valid"] == pytest.approx(0.800)
    assert result["intent"] == pytest.approx(0.800)
    assert result["budget"] == pytest.approx(1.000)
    assert result["needs_human"] == pytest.approx(6 / 7)
    assert result["injection"] == pytest.approx(1.000)


def test_undefined_slice_metric_is_none() -> None:
    result = run_replay("v2", "dev")
    assert result["by_slice"]["normal"]["needs_human"] is None
