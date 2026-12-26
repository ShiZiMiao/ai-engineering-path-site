"""Verifiers for the chapter 16 labs.

``RuleVerifier`` is an oracle: it can recompute the reference answer, so it
is an upper bound, not a deployable verifier.  If you have it, you do not
need the model.  ``NoisyVerifier`` is a realistic toy: it accepts correct
answers with ``sensitivity`` and wrong answers with ``false_positive``.
"""

from __future__ import annotations

import random
from collections.abc import Sequence
from typing import Any

from tasks import Task
from voting import normalize_answer


class RuleVerifier:
    """Oracle/upper bound: recompute the answer and compare exactly."""

    def __init__(self, task: Task) -> None:
        self.task = task

    def score(self, chain: Any) -> float:
        return 1.0 if normalize_answer(chain.answer) == self.task.answer_yuan else 0.0

    def step_ok(self, chain: Any) -> list[bool]:
        reference = [value for _, value in self.task.step_values()]
        return [
            index < len(reference) and step.value == reference[index]
            for index, step in enumerate(chain.steps)
        ]


class StepVerifier:
    """Process verifier: accept only when every visible step matches."""

    def __init__(self, task: Task) -> None:
        self.task = task
        self.reference = [value for _, value in self.task.step_values()]

    def score(self, chain: Any) -> float:
        if len(chain.steps) != len(self.reference):
            return 0.0
        for index, step in enumerate(chain.steps):
            if step.value != self.reference[index]:
                return 0.0
        return 1.0

    def first_bad_step(self, chain: Any) -> int | None:
        for index, step in enumerate(chain.steps):
            if index >= len(self.reference) or step.value != self.reference[index]:
                return index + 1
        return None


class NoisyVerifier:
    """A realistic toy verifier: imperfect sensitivity and false positives."""

    def __init__(
        self,
        base: RuleVerifier | StepVerifier,
        sensitivity: float = 0.9,
        false_positive: float = 0.1,
        seed: int = 1603,
    ) -> None:
        if not 0.0 <= sensitivity <= 1.0:
            raise ValueError("sensitivity must be between 0 and 1")
        if not 0.0 <= false_positive <= 1.0:
            raise ValueError("false_positive must be between 0 and 1")
        self.base = base
        self.sensitivity = sensitivity
        self.false_positive = false_positive
        self.rng = random.Random(seed)

    def score(self, chain: Any) -> float:
        perfect = self.base.score(chain) == 1.0
        if perfect:
            return 1.0 if self.rng.random() < self.sensitivity else 0.0
        return 1.0 if self.rng.random() < self.false_positive else 0.0


def best_of_n(chains: Sequence[Any], verifier: Any) -> Any:
    """Pick the highest-scoring chain; ties keep the first sample."""
    if not chains:
        raise ValueError("best_of_n needs at least one chain")
    best = chains[0]
    best_score = verifier.score(best)
    for chain in chains[1:]:
        score = verifier.score(chain)
        if score > best_score:
            best, best_score = chain, score
    return best


# Identity: with a perfect verifier, binary scoring, no abstention, and
# correct answer normalization, best-of-N is exactly pass@N: if any sample
# is correct, the oracle gives it score 1 and selects it.
