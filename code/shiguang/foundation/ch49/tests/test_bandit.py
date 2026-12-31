from __future__ import annotations

import random

import bandit


def test_update_value_is_incremental_mean() -> None:
    assert bandit.update_value(0.0, 1.0, 1) == 1.0
    assert abs(bandit.update_value(1.0, 0.0, 2) - 0.5) < 1e-12
    assert abs(bandit.update_value(0.5, 1.0, 2) - 0.75) < 1e-12


def test_choose_arm_uses_best_when_not_exploring() -> None:
    rng = random.Random(0)
    assert bandit.choose_arm([0.0, 1.0, 0.0, 0.0], 0.0, rng) == 1


def test_reward_definition_changes_the_best_arm() -> None:
    assert bandit.best_expected_arm("click") == 0
    assert bandit.best_expected_arm("deal") == 1
    assert bandit.best_expected_arm("satisfied") == 1


def test_run_once_is_deterministic() -> None:
    first = bandit.run_once("satisfied", steps=20, epsilon=0.1, seed=7)
    second = bandit.run_once("satisfied", steps=20, epsilon=0.1, seed=7)
    assert first == second
    assert sum(first["pulls"]) == 20


def test_run_all_reports_three_rewards() -> None:
    results = bandit.run_all(steps=10, epsilon=0.1, repeats=2, seed=1)
    assert [result["reward"] for result in results] == ["click", "deal", "satisfied"]
    for result in results:
        assert sum(result["mean_pulls"]) == 10
