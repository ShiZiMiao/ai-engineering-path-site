"""Token and cost arithmetic for chapter 16; mirrors chapter 15's formulas."""

from __future__ import annotations

from dataclasses import dataclass

from tasks import Task

PROMPT_TOKENS = 80
STEP_TOKENS = 40
ANSWER_TOKENS = 8
MODEL_VERIFIER_TOKENS = 30
LONG_COT_TOKENS = 400


def cot_tokens(task: Task) -> int:
    return PROMPT_TOKENS + len(task.step_values()) * STEP_TOKENS + ANSWER_TOKENS


def strategy_tokens(strategy: str, task: Task, n: int = 1) -> int:
    """Teaching token estimates; not tokenizer counts."""
    if n <= 0:
        raise ValueError("n must be positive")
    direct = PROMPT_TOKENS + ANSWER_TOKENS
    cot = cot_tokens(task)
    if strategy == "direct":
        return direct
    if strategy == "cot":
        return cot
    if strategy == "sc":
        return n * cot
    if strategy == "best_of_rule":
        return n * cot
    if strategy == "best_of_model":
        return n * (cot + MODEL_VERIFIER_TOKENS)
    if strategy == "long_cot":
        return PROMPT_TOKENS + LONG_COT_TOKENS + ANSWER_TOKENS
    raise ValueError(f"unknown strategy: {strategy}")


def api_cost(
    input_tokens: float,
    output_tokens: float,
    price_in_per_1m: float,
    price_out_per_1m: float,
) -> float:
    if min(input_tokens, output_tokens, price_in_per_1m, price_out_per_1m) < 0:
        raise ValueError("tokens and prices must not be negative")
    return input_tokens * price_in_per_1m / 1e6 + output_tokens * price_out_per_1m / 1e6


def local_cost(machine_hour_price: float, tokens_per_s: float, output_tokens: float) -> float:
    if tokens_per_s <= 0:
        raise ValueError("tokens_per_s must be positive")
    if machine_hour_price < 0 or output_tokens < 0:
        raise ValueError("price and tokens must not be negative")
    return machine_hour_price / (3600.0 * tokens_per_s) * output_tokens


@dataclass(frozen=True)
class Workload:
    eval_items: int = 240
    eval_runs_per_day: int = 5
    input_tokens_per_item: int = PROMPT_TOKENS
    cot_tokens_per_item: int = 288
    drafts_per_day: int = 600
    draft_input_tokens: int = PROMPT_TOKENS
    draft_output_tokens: int = ANSWER_TOKENS


def eval_run_tokens(workload: Workload, n: int) -> tuple[int, int]:
    if n <= 0:
        raise ValueError("n must be positive")
    input_tokens = workload.eval_items * n * workload.input_tokens_per_item
    output_tokens = workload.eval_items * n * workload.cot_tokens_per_item
    return input_tokens, output_tokens


def summarize(workload: Workload, n: int, price_in: float, price_out: float) -> dict[str, float]:
    input_tokens, output_tokens = eval_run_tokens(workload, n)
    one_run = api_cost(input_tokens, output_tokens, price_in, price_out)
    daily_eval = one_run * workload.eval_runs_per_day
    draft = api_cost(
        workload.drafts_per_day * workload.draft_input_tokens,
        workload.drafts_per_day * workload.draft_output_tokens,
        price_in,
        price_out,
    )
    return {
        "input_tokens": float(input_tokens),
        "output_tokens": float(output_tokens),
        "one_eval_run": one_run,
        "daily_eval": daily_eval,
        "daily_draft": draft,
        "daily_total": daily_eval + draft,
    }
