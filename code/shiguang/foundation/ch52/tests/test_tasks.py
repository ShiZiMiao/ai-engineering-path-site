from __future__ import annotations

from collections import Counter

from tasks import DIFFICULTIES, half_up, make_tasks, pre_round_is_half


def test_counts_and_ids() -> None:
    items = make_tasks()
    assert len(items) == 48
    assert Counter(task.difficulty for task in items) == {
        "easy": 16,
        "medium": 16,
        "hard": 16,
    }
    assert len({task.qid for task in items}) == 48
    assert items[0].qid == "Q1601"
    assert items[-1].qid == "Q1648"


def test_answers_match_formula_and_range() -> None:
    for task in make_tasks():
        value = task.step_values()[-1][1]
        assert half_up(value) == task.answer_yuan
        assert 30 <= task.answer_yuan <= 500
        assert 120 <= task.listed_price <= 500


def test_no_half_values() -> None:
    for task in make_tasks():
        assert not pre_round_is_half(task.pre_round())
        assert not task.is_half()


def test_deterministic() -> None:
    first = [task.to_row() for task in make_tasks(seed=1601)]
    second = [task.to_row() for task in make_tasks(seed=1601)]
    assert first == second


def test_step_counts() -> None:
    for task in make_tasks():
        expected = {"easy": 1, "medium": 3, "hard": 5}[task.difficulty]
        assert len(task.step_values()) == expected
        assert len(task.steps()) == expected
        assert task.difficulty in DIFFICULTIES
