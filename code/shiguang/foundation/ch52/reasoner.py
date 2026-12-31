"""A deterministic stub "model" for the chapter 16 test-time labs.

This is a teaching simulator, not a language model.  Direct answering uses
an exogenous per-difficulty success parameter; chain-of-thought (CoT) walks
the task steps with an independent per-step success parameter.  Wrong
answers are offsets; ``diversity`` controls whether they spread out or
collapse onto one wrong value.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from decimal import Decimal

from tasks import Task, half_up

PROMPT_TOKENS = 80
STEP_TOKENS = 40
ANSWER_TOKENS = 8


@dataclass(frozen=True)
class Step:
    index: int
    text: str
    value: Decimal
    correct: bool


@dataclass(frozen=True)
class Chain:
    steps: list[Step]
    answer: int | None
    tokens: int
    mode: str


class Reasoner:
    """Stub model with direct and CoT modes."""

    def __init__(
        self,
        direct: dict[str, float],
        step_prob: float = 0.95,
        diversity: float = 1.0,
        seed: int = 1602,
        offsets: tuple[int, ...] = (-10, -5, -2, -1, 1, 2, 5, 10),
    ) -> None:
        if not 0.0 <= diversity <= 1.0:
            raise ValueError("diversity must be between 0 and 1")
        if not 0.0 <= step_prob <= 1.0:
            raise ValueError("step_prob must be between 0 and 1")
        self.direct = direct
        self.step_prob = step_prob
        self.diversity = diversity
        self.offsets = offsets
        self.rng = random.Random(seed)

    def _offset(self) -> int:
        # Low diversity -> the same wrong answer tends to repeat; high
        # diversity -> errors spread across offsets.
        if self.rng.random() > self.diversity:
            return 5
        return self.rng.choice(self.offsets)

    def sample_direct(self, task: Task) -> Chain:
        tokens = PROMPT_TOKENS + ANSWER_TOKENS
        if self.rng.random() < self.direct[task.difficulty]:
            answer = task.answer_yuan
        else:
            answer = task.answer_yuan
            while answer == task.answer_yuan:
                answer = task.answer_yuan + self._offset()
        return Chain(steps=[], answer=answer, tokens=tokens, mode="direct")

    def sample_cot(self, task: Task) -> Chain:
        reference = task.step_values()
        values = [value for _, value in reference]
        increments = [values[0]] + [
            values[index] - values[index - 1] for index in range(1, len(values))
        ]
        current = Decimal(0)
        steps: list[Step] = []
        for index, increment in enumerate(increments, start=1):
            if self.rng.random() < self.step_prob:
                current += increment
            else:
                current += increment + Decimal(self._offset())
            steps.append(
                Step(
                    index=index,
                    text=f"{reference[index - 1][0]}：{current:.2f}",
                    value=current,
                    correct=current == values[index - 1],
                )
            )
        tokens = PROMPT_TOKENS + len(steps) * STEP_TOKENS + ANSWER_TOKENS
        return Chain(steps=steps, answer=half_up(current), tokens=tokens, mode="cot")

    def sample(self, task: Task, mode: str) -> Chain:
        if mode == "direct":
            return self.sample_direct(task)
        if mode == "cot":
            return self.sample_cot(task)
        raise ValueError(f"unknown mode: {mode}")

    def sample_many(self, task: Task, n: int, mode: str = "cot") -> list[Chain]:
        if n <= 0:
            raise ValueError("n must be positive")
        return [self.sample(task, mode) for _ in range(n)]
