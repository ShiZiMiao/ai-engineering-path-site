from __future__ import annotations

import numpy as np

from hacking import run_hacking
from preferences import generate_pairs
from reward_model import train_reward


def test_hacking_rows_and_monotone_reward() -> None:
    items, pairs = generate_pairs(120, gen_seed=2061, split_seed=2062, label_noise=0.08)
    weights, _ = train_reward(pairs, epochs=300, learning_rate=0.2, l2=0.001)
    item_map = {item.prompt_id: item for item in items}
    rows = run_hacking(
        pairs,
        item_map,
        weights,
        n_list=(1, 2, 4, 8),
        stuffed_ratio=0.5,
        seed=2063,
    )
    assert [row["n"] for row in rows] == [1, 2, 4, 8]
    scores = [float(row["mean_rm_score"]) for row in rows]
    assert all(scores[index + 1] >= scores[index] for index in range(len(scores) - 1))
    assert float(rows[0]["fact_rate"]) == 1.0  # N=1 is a normal candidate
    for row in rows:
        assert 0.0 <= float(row["fact_rate"]) <= 1.0
        assert float(row["mean_length"]) > 0.0


def test_high_n_selects_stuffed_and_raises_rm_score() -> None:
    items, pairs = generate_pairs(120, gen_seed=2061, split_seed=2062, label_noise=0.08)
    test_pairs = [pair for pair in pairs if pair["split"] == "test"]
    assert len(test_pairs) >= 8
    item_map = {item.prompt_id: item for item in items}
    # Strongly prefer long answers with many claims, so the stuffed candidate wins.
    weights = np.asarray([0.0, 10.0, 0.0, 0.0, 10.0, 0.0], dtype=float)
    rows = run_hacking(
        test_pairs,
        item_map,
        weights,
        n_list=(1, 8),
        stuffed_ratio=0.5,
        seed=2063,
    )
    assert float(rows[0]["fact_rate"]) == 1.0
    assert float(rows[-1]["fact_rate"]) < 1.0
    # 只比较 N=1 与 N=8，不假设每个 N 都单调下降。
    assert float(rows[-1]["mean_rm_score"]) > float(rows[0]["mean_rm_score"])


def test_single_prompt_high_n_lowers_fact_rate_and_utility() -> None:
    items, pairs = generate_pairs(30, gen_seed=2061, split_seed=2062, label_noise=0.08)
    test_pair = next(pair for pair in pairs if pair["split"] == "test")
    item_map = {item.prompt_id: item for item in items}
    weights = np.asarray([0.0, 10.0, 0.0, 0.0, 10.0, 0.0], dtype=float)
    rows = run_hacking(
        [test_pair],
        item_map,
        weights,
        n_list=(1, 8),
        stuffed_ratio=0.5,
        seed=2063,
    )
    assert float(rows[0]["fact_rate"]) == 1.0
    assert float(rows[-1]["fact_rate"]) < 1.0
    assert float(rows[-1]["mean_utility"]) < float(rows[0]["mean_utility"])


def test_hacking_is_deterministic() -> None:
    items, pairs = generate_pairs(60, gen_seed=2061, split_seed=2062, label_noise=0.08)
    weights, _ = train_reward(pairs, epochs=200, learning_rate=0.2, l2=0.001)
    item_map = {item.prompt_id: item for item in items}
    first = run_hacking(pairs, item_map, weights, (1, 2, 4), 0.5, 2063)
    second = run_hacking(pairs, item_map, weights, (1, 2, 4), 0.5, 2063)
    assert first == second
