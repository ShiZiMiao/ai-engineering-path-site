from __future__ import annotations

import pytest

from budget import (
    Workload,
    api_cost,
    cot_tokens,
    eval_run_tokens,
    local_cost,
    strategy_tokens,
    summarize,
)
from tasks import make_tasks


def test_token_multipliers() -> None:
    hard = next(task for task in make_tasks() if task.difficulty == "hard")
    assert cot_tokens(hard) == 80 + 5 * 40 + 8
    assert strategy_tokens("direct", hard) == 88
    assert strategy_tokens("cot", hard) == 288
    assert strategy_tokens("sc", hard, n=8) == 8 * 288
    assert strategy_tokens("best_of_rule", hard, n=8) == 8 * 288
    assert strategy_tokens("best_of_model", hard, n=8) == 8 * (288 + 30)
    assert strategy_tokens("long_cot", hard) == 80 + 400 + 8


def test_api_and_local_cost() -> None:
    assert api_cost(1_000_000, 0, 2.0, 8.0) == 2.0
    assert api_cost(0, 1_000_000, 2.0, 8.0) == 8.0
    assert local_cost(3.0, 15.0, 1_000_000) == pytest.approx(3.0 / (3600 * 15) * 1_000_000)


def test_bad_inputs() -> None:
    with pytest.raises(ValueError):
        strategy_tokens("sc", make_tasks()[0], n=0)
    with pytest.raises(ValueError):
        api_cost(-1, 0, 1.0, 1.0)
    with pytest.raises(ValueError):
        local_cost(1.0, 0, 10)


def test_eval_tokens_and_summary() -> None:
    workload = Workload()
    input_tokens, output_tokens = eval_run_tokens(workload, 1)
    assert input_tokens == 240 * 80
    assert output_tokens == 240 * 288
    one = summarize(workload, 1, 2.0, 8.0)
    eight = summarize(workload, 8, 2.0, 8.0)
    assert eight["one_eval_run"] == pytest.approx(one["one_eval_run"] * 8)
    assert eight["daily_total"] > one["daily_total"]
