from __future__ import annotations

from dataclasses import replace

from reasoner import Reasoner
from tasks import make_tasks
from verifier import NoisyVerifier, RuleVerifier, StepVerifier, best_of_n


def perfect_chain(task):
    reasoner = Reasoner(
        {"easy": 1.0, "medium": 1.0, "hard": 1.0},
        step_prob=1.0,
        seed=1,
    )
    return reasoner.sample_cot(task)


def test_rule_verifier() -> None:
    task = make_tasks()[0]
    chain = perfect_chain(task)
    verifier = RuleVerifier(task)
    assert verifier.score(chain) == 1.0
    assert verifier.score(replace(chain, answer=task.answer_yuan + 1)) == 0.0


def test_step_verifier() -> None:
    task = next(item for item in make_tasks() if item.difficulty == "medium")
    chain = perfect_chain(task)
    verifier = StepVerifier(task)
    assert verifier.score(chain) == 1.0
    assert verifier.first_bad_step(chain) is None
    bad_steps = list(chain.steps)
    bad_steps[1] = replace(bad_steps[1], value=bad_steps[1].value + 1)
    bad = replace(chain, steps=bad_steps)
    assert verifier.score(bad) == 0.0
    assert verifier.first_bad_step(bad) == 2


def test_noisy_verifier_is_deterministic() -> None:
    task = make_tasks()[0]
    chain = perfect_chain(task)
    first = NoisyVerifier(RuleVerifier(task), seed=11)
    second = NoisyVerifier(RuleVerifier(task), seed=11)
    assert [first.score(chain) for _ in range(5)] == [second.score(chain) for _ in range(5)]


def test_best_of_n_with_oracle() -> None:
    task = make_tasks()[0]
    good = perfect_chain(task)
    bad = replace(good, answer=task.answer_yuan + 1)
    picked = best_of_n([bad, good], RuleVerifier(task))
    assert picked.answer == task.answer_yuan
