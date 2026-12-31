"""Answer normalization and voting for the chapter 16 labs."""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Sequence
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from tasks import Task

_NUMBER = re.compile(r"-?\d+(?:\.\d+)?")
_STRIP = str.maketrans({",": "", "，": "", "¥": "", "￥": "", "$": "", "元": ""})


def normalize_answer(raw: Any) -> int | None:
    """Turn common answer spellings into an integer yuan value.

    ``260``, ``260.0``, ``约 260 元`` and ``¥260`` all become 260.
    Returns ``None`` when no number can be found.
    """
    if raw is None:
        return None
    if isinstance(raw, bool):
        return None
    if isinstance(raw, int):
        return raw
    if isinstance(raw, float):
        return int(Decimal(str(raw)).quantize(Decimal(1), rounding=ROUND_HALF_UP))
    text = str(raw).translate(_STRIP)
    match = _NUMBER.search(text)
    if not match:
        return None
    value = Decimal(match.group())
    return int(value.quantize(Decimal(1), rounding=ROUND_HALF_UP))


def majority_vote(answers: Sequence[int | None]) -> int | None:
    """Majority vote; on a tie return the first usable answer."""
    usable = [answer for answer in answers if answer is not None]
    if not usable:
        return None
    counts = Counter(usable)
    top = max(counts.values())
    winners = [answer for answer in counts if counts[answer] == top]
    if len(winners) == 1:
        return winners[0]
    return usable[0]


def pass_at_k(chains: Sequence[Any], task: Task) -> bool:
    """True when at least one sample has the reference answer."""
    return any(normalize_answer(chain.answer) == task.answer_yuan for chain in chains)


def maj_at_k(chains: Sequence[Any], task: Task) -> bool:
    """True when the majority-voted answer equals the reference."""
    vote = majority_vote([normalize_answer(chain.answer) for chain in chains])
    return vote == task.answer_yuan


def summarize(chains: Sequence[Any], task: Task) -> dict[str, float | int | None]:
    votes = [normalize_answer(chain.answer) for chain in chains]
    return {
        "n": len(chains),
        "vote": majority_vote(votes),
        "pass": int(pass_at_k(chains, task)),
        "maj": int(maj_at_k(chains, task)),
    }
