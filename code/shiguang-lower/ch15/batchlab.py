"""A deterministic continuous-batching toy server.

Requests arrive over time.  At every decode step the server advances all
active requests by one token; a new request joins at a step boundary when a
slot is free.  Step time grows with the active batch, which is the whole point:
batching trades KV memory for throughput.

The numbers are a teaching model, not a benchmark of any engine.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass

STEP_BASE_MS = 12.0
STEP_PER_ITEM_MS = 3.0


@dataclass
class Request:
    idx: int
    arrive: float
    output_tokens: int


@dataclass
class BatchRow:
    max_batch: int
    capacity_per_s: float
    throughput_tokens_per_s: float
    p50_s: float
    p95_s: float
    mean_s: float
    max_active: int


def build_requests(count: int = 120, rate_per_s: float = 3.0, seed: int = 1502) -> list[Request]:
    if count <= 0 or rate_per_s <= 0:
        raise ValueError("count and rate_per_s must be positive")
    rng = random.Random(seed)
    gap = 1.0 / rate_per_s
    now = 0.0
    requests: list[Request] = []
    for idx in range(count):
        now += gap + rng.uniform(-0.05 * gap, 0.05 * gap)
        requests.append(Request(idx=idx, arrive=max(now, 0.0), output_tokens=48 + 12 * (idx % 5)))
    return requests


def percentile(values: list[float], pct: float) -> float:
    """Nearest-rank percentile; pct in [0, 100]."""
    if not values:
        raise ValueError("values must not be empty")
    ordered = sorted(values)
    rank = max(1, math.ceil(pct / 100.0 * len(ordered)))
    return ordered[min(rank, len(ordered)) - 1]


def step_time_s(active: int) -> float:
    return (STEP_BASE_MS + STEP_PER_ITEM_MS * active) / 1000.0


def capacity_per_s(max_batch: int, avg_output: float = 72.0) -> float:
    """Sustained request rate when the batch is always full."""
    return max_batch / (avg_output * step_time_s(max_batch))


def simulate(requests: list[Request], max_batch: int) -> BatchRow:
    if max_batch <= 0:
        raise ValueError("max_batch must be positive")
    if not requests:
        raise ValueError("requests must not be empty")
    ordered = sorted(requests, key=lambda r: r.arrive)
    index = 0
    active: list[list[float]] = []
    latencies: list[float] = []
    total_tokens = 0
    max_active = 0
    now = ordered[0].arrive

    while index < len(ordered) or active:
        while index < len(ordered) and ordered[index].arrive <= now and len(active) < max_batch:
            active.append([float(ordered[index].output_tokens), ordered[index].arrive])
            index += 1
        if not active:
            now = max(now, ordered[index].arrive)
            continue
        max_active = max(max_active, len(active))
        now += step_time_s(len(active))
        still_active: list[list[float]] = []
        for remaining, arrive in active:
            remaining -= 1
            total_tokens += 1
            if remaining <= 0:
                latencies.append(now - arrive)
            else:
                still_active.append([remaining, arrive])
        active = still_active

    makespan = now - ordered[0].arrive
    return BatchRow(
        max_batch=max_batch,
        capacity_per_s=capacity_per_s(max_batch),
        throughput_tokens_per_s=total_tokens / makespan if makespan > 0 else 0.0,
        p50_s=percentile(latencies, 50),
        p95_s=percentile(latencies, 95),
        mean_s=sum(latencies) / len(latencies),
        max_active=max_active,
    )


def run(
    count: int = 120,
    rate_per_s: float = 3.0,
    batch_sizes: list[int] | None = None,
    seed: int = 1502,
) -> list[BatchRow]:
    requests = build_requests(count=count, rate_per_s=rate_per_s, seed=seed)
    sizes = batch_sizes or [1, 2, 4, 8]
    if any(size <= 0 for size in sizes):
        raise ValueError("batch sizes must be positive")
    return [simulate(requests, size) for size in sizes]
