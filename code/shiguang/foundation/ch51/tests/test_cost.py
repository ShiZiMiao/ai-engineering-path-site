from __future__ import annotations

import pytest

import costs

WORKLOAD = {
    "eval_items": 240,
    "eval_input_tokens": 300,
    "eval_output_tokens": 60,
    "eval_runs_per_day": 5,
    "drafts_per_day": 600,
    "draft_input_tokens": 400,
    "draft_output_tokens": 100,
}


def test_local_cost_per_1m() -> None:
    assert costs.local_cost_per_1m(3.0, 15.0) == pytest.approx(55.5555556)


def test_api_cost_per_request() -> None:
    assert costs.api_cost(300, 60, 2.0, 8.0) == pytest.approx(0.00108)


def test_daily_summary() -> None:
    summary = costs.summarize(WORKLOAD, 2.0, 8.0, 3.0, 15.0, 100.0)
    assert summary["api_eval_run"] == pytest.approx(0.2592)
    assert summary["api_daily"] == pytest.approx(2.256)
    assert summary["eval_local_s"] == pytest.approx(1680.0)
    assert summary["local_hours"] == pytest.approx(4.1111111)
    assert summary["local_daily"] == pytest.approx(12.3333333)
    assert summary["local_prefill_hours"] == pytest.approx(1.6666667)
    assert summary["local_decode_hours"] == pytest.approx(2.4444444)


def test_invalid_tokens_per_s() -> None:
    with pytest.raises(ValueError):
        costs.local_cost_per_1m(3.0, 0.0)


def test_invalid_prefill_speed() -> None:
    with pytest.raises(ValueError):
        costs.summarize(WORKLOAD, 2.0, 8.0, 3.0, 15.0, 0.0)
