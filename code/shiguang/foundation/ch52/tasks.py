"""Generate the 48 synthetic multi-step pricing tasks for chapter 16.

The formula is a teaching subset of docs/case-shiguang.md §6.9:
it drops the date term, the Gaussian noise and the final clip.  The
parameters (0.85, condition/switch bonuses, 8 yuan accessory, 0.4 per
month) are the same teaching parameters, not platform rules.
"""

from __future__ import annotations

import csv
import json
import random
from dataclasses import dataclass, replace
from decimal import ROUND_FLOOR, ROUND_HALF_UP, Decimal
from pathlib import Path

CONDITION_BONUS = {"八成新": -12, "九成新": 0, "全新": 18}
SWITCH_BONUS = {"青轴": 0, "红轴": 5, "茶轴": 3, "静音红轴": 10}
USAGE_RANGE = {"全新": (0, 3), "九成新": (2, 24), "八成新": (12, 60)}
DIFFICULTIES = ("easy", "medium", "hard")
STEP_COUNT = {"easy": 1, "medium": 3, "hard": 5}
PRICE_RANGE = (120, 500)
ANSWER_RANGE = (30, 500)


def half_up(value: Decimal) -> int:
    """Round half up (0.5 away from zero); answers are positive."""
    return int(value.quantize(Decimal(1), rounding=ROUND_HALF_UP))


def pre_round_is_half(value: Decimal) -> bool:
    """True when the value ends in exactly .5, so half-up has two readings."""
    floor = value.to_integral_value(rounding=ROUND_FLOOR)
    return value - floor == Decimal("0.5")


@dataclass(frozen=True)
class Task:
    qid: str
    difficulty: str
    listed_price: int
    condition: str
    switch_type: str
    has_box: bool
    usage_months: int
    answer_yuan: int

    def step_values(self) -> list[tuple[str, Decimal]]:
        """Cumulative values for the 1/3/5 steps, in yuan."""
        base = Decimal(self.listed_price) * Decimal("0.85")
        values: list[tuple[str, Decimal]] = [("按 0.85 折出基准价", base)]
        if self.difficulty == "easy":
            return values
        condition = base + Decimal(CONDITION_BONUS[self.condition])
        values.append((f"加成色（{self.condition}）", condition))
        switch = condition + Decimal(SWITCH_BONUS[self.switch_type])
        values.append((f"加轴体（{self.switch_type}）", switch))
        if self.difficulty == "medium":
            return values
        boxed = switch + Decimal(8 if self.has_box else 0)
        values.append(("加配件（有盒 +8）", boxed))
        used = boxed - Decimal("0.4") * Decimal(self.usage_months)
        values.append((f"减使用月数（{self.usage_months} 个月）", used))
        return values

    def steps(self) -> list[str]:
        return [
            f"{i + 1}. {label}：{value:.2f}" for i, (label, value) in enumerate(self.step_values())
        ]

    def pre_round(self) -> Decimal:
        return self.step_values()[-1][1]

    def is_half(self) -> bool:
        return pre_round_is_half(self.pre_round())

    def to_row(self) -> dict[str, str | int]:
        return {
            "qid": self.qid,
            "difficulty": self.difficulty,
            "listed_price": self.listed_price,
            "condition": self.condition,
            "switch_type": self.switch_type,
            "has_box": "是" if self.has_box else "否",
            "usage_months": self.usage_months,
            "answer_yuan": self.answer_yuan,
        }


def _build(
    qid: str,
    difficulty: str,
    listed_price: int,
    condition: str,
    switch_type: str,
    has_box: bool,
    usage_months: int,
) -> Task:
    task = Task(
        qid=qid,
        difficulty=difficulty,
        listed_price=listed_price,
        condition=condition,
        switch_type=switch_type,
        has_box=has_box,
        usage_months=usage_months,
        answer_yuan=0,
    )
    answer = half_up(task.pre_round())
    return replace(task, answer_yuan=answer)


def make_tasks(seed: int = 1601, per_difficulty: int = 16) -> list[Task]:
    """Return 48 deterministic tasks: 16 easy, 16 medium, 16 hard."""
    rng = random.Random(seed)
    tasks: list[Task] = []
    qid = 1601
    for difficulty in DIFFICULTIES:
        made = 0
        attempts = 0
        while made < per_difficulty:
            attempts += 1
            if attempts > 10_000:
                raise RuntimeError(f"cannot generate enough {difficulty} tasks")
            price = rng.randint(*PRICE_RANGE)
            condition = rng.choice(list(CONDITION_BONUS))
            switch_type = rng.choice(list(SWITCH_BONUS))
            has_box = rng.random() < 0.5
            low, high = USAGE_RANGE[condition]
            usage_months = rng.randint(low, high)
            task = _build(
                f"Q{qid:04d}",
                difficulty,
                price,
                condition,
                switch_type,
                has_box,
                usage_months,
            )
            if task.is_half():
                continue
            if not (ANSWER_RANGE[0] <= task.answer_yuan <= ANSWER_RANGE[1]):
                continue
            tasks.append(task)
            qid += 1
            made += 1
    return tasks


def write_tasks(tasks: list[Task], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = list(tasks[0].to_row().keys())
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for task in tasks:
            writer.writerow(task.to_row())


def write_summary(tasks: list[Task], path: Path, seed: int = 1601) -> None:
    counts = {difficulty: 0 for difficulty in DIFFICULTIES}
    for task in tasks:
        counts[task.difficulty] += 1
    payload = {
        "total": len(tasks),
        "counts": counts,
        "seed": seed,
        "price_range": list(PRICE_RANGE),
        "answer_range": list(ANSWER_RANGE),
        "note": "synthetic teaching tasks; not platform data",
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    base = Path(__file__).resolve().parent
    items = make_tasks()
    write_tasks(items, base / "data" / "tasks.csv")
    write_summary(items, base / "data" / "summary.json")
    print(f"wrote {len(items)} tasks")
