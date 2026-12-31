from __future__ import annotations

import pytest

from reasoner import ANSWER_TOKENS, PROMPT_TOKENS, STEP_TOKENS, Reasoner
from tasks import make_tasks

DIRECT = {"easy": 1.0, "medium": 1.0, "hard": 1.0}


def test_direct_perfect() -> None:
    reasoner = Reasoner(DIRECT, step_prob=1.0, seed=7)
    assert all(reasoner.sample_direct(task).answer == task.answer_yuan for task in make_tasks())


def test_cot_perfect() -> None:
    reasoner = Reasoner(DIRECT, step_prob=1.0, seed=7)
    for task in make_tasks():
        chain = reasoner.sample_cot(task)
        assert chain.answer == task.answer_yuan
        assert all(step.correct for step in chain.steps)


def test_cot_can_fail() -> None:
    task = next(item for item in make_tasks() if item.difficulty == "hard")
    chain = Reasoner(DIRECT, step_prob=0.0, seed=7).sample_cot(task)
    assert not all(step.correct for step in chain.steps)


def test_tokens() -> None:
    reasoner = Reasoner(DIRECT, step_prob=1.0, seed=7)
    for task in make_tasks():
        cot = reasoner.sample_cot(task)
        expected = PROMPT_TOKENS + len(task.step_values()) * STEP_TOKENS + ANSWER_TOKENS
        assert cot.tokens == expected
        assert reasoner.sample_direct(task).tokens == PROMPT_TOKENS + ANSWER_TOKENS


def test_bad_parameters() -> None:
    with pytest.raises(ValueError):
        Reasoner(DIRECT, diversity=1.5)
    with pytest.raises(ValueError):
        Reasoner(DIRECT, step_prob=-0.1)
    with pytest.raises(ValueError):
        Reasoner(DIRECT).sample_many(make_tasks()[0], 0)
