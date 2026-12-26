from __future__ import annotations

import batchlab


def test_percentile_nearest_rank() -> None:
    values = [1.0, 2.0, 3.0, 4.0, 5.0]
    assert batchlab.percentile(values, 50) == 3.0
    assert batchlab.percentile(values, 95) == 5.0
    assert batchlab.percentile(values, 0) == 1.0


def test_deterministic_for_the_same_seed() -> None:
    first = batchlab.run(count=40, rate_per_s=3.0, batch_sizes=[1, 4], seed=1502)
    second = batchlab.run(count=40, rate_per_s=3.0, batch_sizes=[1, 4], seed=1502)
    assert [(row.p50_s, row.p95_s) for row in first] == [(row.p50_s, row.p95_s) for row in second]


def test_batch_cap_is_respected() -> None:
    requests = batchlab.build_requests(count=30, rate_per_s=3.0, seed=1502)
    row = batchlab.simulate(requests, max_batch=2)
    assert row.max_active <= 2
    assert row.p50_s <= row.p95_s
    assert row.throughput_tokens_per_s > 0.0


def test_capacity_formula() -> None:
    # 1 / (72 * 0.015) = 0.9259...
    assert abs(batchlab.capacity_per_s(1) - 0.9259259) < 1e-6
