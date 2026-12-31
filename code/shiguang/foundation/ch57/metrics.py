"""Small metric helpers for the chapter 21 proxy evaluation."""

from __future__ import annotations

import math
from collections import Counter
from typing import Iterable, Sequence


def accuracy(y_true: Sequence[int], y_pred: Sequence[int]) -> float:
    if not y_true:
        return 0.0
    return sum(int(a == b) for a, b in zip(y_true, y_pred)) / len(y_true)


def joint_accuracy(y_true: Sequence[tuple[int, ...]], y_pred: Sequence[tuple[int, ...]]) -> float:
    if not y_true:
        return 0.0
    return sum(int(a == b) for a, b in zip(y_true, y_pred)) / len(y_true)


def confusion(y_true: Sequence[int], y_pred: Sequence[int], n_classes: int) -> list[list[int]]:
    matrix = [[0 for _ in range(n_classes)] for _ in range(n_classes)]
    for truth, prediction in zip(y_true, y_pred):
        matrix[int(truth)][int(prediction)] += 1
    return matrix


def diversity(predictions: Iterable[tuple[int, ...]]) -> dict[str, float]:
    """Unique-combination ratio plus entropy over predicted combinations.

    This is a proxy for mode coverage, not a distribution distance. It answers
    whether one prompt produces more than one visual/attribute mode.
    """
    values = list(predictions)
    if not values:
        return {"unique_ratio": 0.0, "entropy": 0.0}
    counts = Counter(values)
    total = len(values)
    entropy = -sum((count / total) * math.log(count / total) for count in counts.values())
    return {"unique_ratio": len(counts) / total, "entropy": entropy}
