"""Cost arithmetic for local inference and API calls.

All prices come from the config; nothing is hard-coded as a "current" price.
The formulas are the chapter's teaching model, not a billing system.
"""

from __future__ import annotations


def local_cost_per_1m(machine_hour_price: float, tokens_per_s: float) -> float:
    """Decode-only cost of 1M output tokens; ignores prefill, queue and idle time."""
    if tokens_per_s <= 0:
        raise ValueError("tokens_per_s must be positive")
    if machine_hour_price < 0:
        raise ValueError("machine_hour_price must not be negative")
    return machine_hour_price / (3600.0 * tokens_per_s) * 1_000_000


def api_cost(
    input_tokens: float,
    output_tokens: float,
    price_in_per_1m: float,
    price_out_per_1m: float,
) -> float:
    if min(input_tokens, output_tokens, price_in_per_1m, price_out_per_1m) < 0:
        raise ValueError("tokens and prices must not be negative")
    return input_tokens * price_in_per_1m / 1e6 + output_tokens * price_out_per_1m / 1e6


def summarize(
    workload: dict[str, float],
    price_in_per_1m: float,
    price_out_per_1m: float,
    machine_hour_price: float,
    tokens_per_s: float,
    prefill_tokens_per_s: float,
) -> dict[str, float]:
    """Compare one eval run and one day of work under the supplied parameters.

    The local side includes prefill (input tokens) and decode (output tokens);
    the API side prices input and output separately.  ``local_per_1m`` stays
    decode-only, so it is labelled as such wherever it is printed.
    """
    if prefill_tokens_per_s <= 0:
        raise ValueError("prefill_tokens_per_s must be positive")
    eval_items = workload["eval_items"]
    eval_input_tokens = eval_items * workload["eval_input_tokens"]
    eval_output_tokens = eval_items * workload["eval_output_tokens"]
    eval_run = api_cost(
        eval_input_tokens,
        eval_output_tokens,
        price_in_per_1m,
        price_out_per_1m,
    )
    eval_daily = eval_run * workload["eval_runs_per_day"]
    draft_input_tokens = workload["drafts_per_day"] * workload["draft_input_tokens"]
    draft_output_tokens = workload["drafts_per_day"] * workload["draft_output_tokens"]
    draft_daily = api_cost(
        draft_input_tokens,
        draft_output_tokens,
        price_in_per_1m,
        price_out_per_1m,
    )
    api_daily = eval_daily + draft_daily

    daily_input_tokens = workload["eval_runs_per_day"] * eval_input_tokens + draft_input_tokens
    daily_output_tokens = workload["eval_runs_per_day"] * eval_output_tokens + draft_output_tokens
    prefill_hours = daily_input_tokens / prefill_tokens_per_s / 3600.0
    decode_hours = daily_output_tokens / tokens_per_s / 3600.0
    local_hours = prefill_hours + decode_hours
    local_daily = local_hours * machine_hour_price
    eval_prefill_s = eval_input_tokens / prefill_tokens_per_s
    eval_decode_s = eval_output_tokens / tokens_per_s
    eval_local_s = eval_prefill_s + eval_decode_s
    return {
        "local_per_1m": local_cost_per_1m(machine_hour_price, tokens_per_s),
        "api_eval_run": eval_run,
        "api_daily": api_daily,
        "local_daily": local_daily,
        "local_hours": local_hours,
        "local_prefill_hours": prefill_hours,
        "local_decode_hours": decode_hours,
        "eval_local_s": eval_local_s,
        "eval_prefill_s": eval_prefill_s,
        "eval_decode_s": eval_decode_s,
    }
