from __future__ import annotations

import numpy as np
import pytest

from sampling import running_proportion, simulate_completion_counts, simulate_summary


def test_same_seed_same_result() -> None:
    first = simulate_completion_counts(44, 32 / 44, 50, np.random.default_rng(42))
    second = simulate_completion_counts(44, 32 / 44, 50, np.random.default_rng(42))
    assert np.array_equal(first, second)


def test_counts_in_range_and_mean() -> None:
    counts = simulate_completion_counts(44, 32 / 44, 1000, np.random.default_rng(42))
    assert counts.min() >= 0
    assert counts.max() <= 44
    assert counts.mean() == pytest.approx(32.0, abs=0.5)
    summary = simulate_summary(counts)
    assert summary["trials"] == 1000
    assert summary["min"] <= summary["mean"] <= summary["max"]


def test_running_proportion() -> None:
    running = running_proportion(32 / 44, 1000, np.random.default_rng(42))
    assert running.shape == (1000,)
    assert np.all((running >= 0.0) & (running <= 1.0))
    assert running[-1] == pytest.approx(32 / 44, abs=0.06)


def test_invalid_sampling_inputs() -> None:
    with pytest.raises(ValueError):
        simulate_completion_counts(0, 0.5, 10)
    with pytest.raises(ValueError):
        simulate_completion_counts(10, 1.2, 10)
    with pytest.raises(ValueError):
        running_proportion(0.5, 0)
