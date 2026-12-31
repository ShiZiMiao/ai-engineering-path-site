"""Small metric helpers for chapter 20.

Wilson intervals and Cohen's kappa are written out; NumPy is used only for
convenience, not for statistical libraries.
"""

from __future__ import annotations

import math
from collections import Counter
from typing import Iterable, Sequence


def accuracy(y_true: Sequence[str], y_pred: Sequence[str]) -> float:
    """Fraction of exact matches; empty predictions count as wrong."""
    if not y_true:
        return 0.0
    return sum(1 for t, p in zip(y_true, y_pred) if t == p and p != "") / len(y_true)


def joint_exact(
    rows: Sequence[dict[str, str]],
    predicted: Sequence[dict[str, str]],
    dims: Sequence[str] = ("category", "color", "condition"),
) -> float:
    """All requested dimensions correct, with empty predictions counting as wrong."""
    if not rows:
        return 0.0
    hits = 0
    for row, pred in zip(rows, predicted):
        if all(pred.get(dim, "") == row[dim] for dim in dims):
            hits += 1
    return hits / len(rows)


def wilson_interval(successes: int, total: int, z: float = 1.96) -> tuple[float, float]:
    """Wilson score interval for a binomial proportion."""
    if total <= 0:
        return (0.0, 0.0)
    p = successes / total
    denom = 1.0 + z * z / total
    centre = (p + z * z / (2 * total)) / denom
    margin = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / denom
    return (max(0.0, centre - margin), min(1.0, centre + margin))


def cohen_kappa(a: Sequence[str], b: Sequence[str]) -> float:
    """Cohen's kappa for two raters on nominal labels."""
    if len(a) != len(b) or not a:
        return 0.0
    n = len(a)
    observed = sum(1 for x, y in zip(a, b) if x == y) / n
    ca = Counter(a)
    cb = Counter(b)
    expected = sum(ca[label] * cb[label] for label in ca) / (n * n)
    if expected >= 1.0:
        # Both raters used one single label; chance agreement is 1, so the
        # coefficient is undefined. Treat perfect observed agreement as 1.0
        # rather than reporting "no agreement".
        return 1.0 if observed >= 1.0 else 0.0
    return (observed - expected) / (1.0 - expected)


def confusion(
    y_true: Sequence[str], y_pred: Sequence[str], labels: Sequence[str]
) -> dict[str, dict[str, int]]:
    """Confusion counts as ``true -> pred -> count``; empty predictions go to "(空)"."""
    table = {label: {other: 0 for other in list(labels) + ["(空)"]} for label in labels}
    for true, pred in zip(y_true, y_pred):
        if true not in table:
            continue
        key = pred if pred in table[true] else "(空)"
        table[true][key] += 1
    return table


def per_class_recall(
    y_true: Sequence[str], y_pred: Sequence[str], labels: Sequence[str]
) -> dict[str, float]:
    """Recall per class; classes absent from ``y_true`` are omitted."""
    out: dict[str, float] = {}
    for label in labels:
        total = sum(1 for value in y_true if value == label)
        if total == 0:
            continue
        hits = sum(1 for t, p in zip(y_true, y_pred) if t == label and p == label)
        out[label] = hits / total
    return out


def group_accuracy(
    rows: Iterable[dict[str, str]],
    predicted: Sequence[dict[str, str]],
    true_key: str,
    pred_key: str,
    group_key: str,
) -> dict[str, dict[str, float | int]]:
    """Accuracy per group, e.g. per lighting condition or per object category."""
    rows_list = list(rows)
    groups: dict[str, list[int]] = {}
    for index, row in enumerate(rows_list):
        groups.setdefault(str(row[group_key]), []).append(index)
    out: dict[str, dict[str, float | int]] = {}
    for group, indices in sorted(groups.items()):
        hits = sum(
            1
            for i in indices
            if predicted[i].get(pred_key, "") == rows_list[i][true_key]
            and predicted[i].get(pred_key, "") != ""
        )
        out[group] = {"n": len(indices), "acc": hits / len(indices)}
    return out


def item_consistency(
    rows: Sequence[dict[str, str]], predicted: Sequence[dict[str, str]]
) -> dict[str, float | int]:
    """How often the same item's images get the same joint prediction."""
    by_item: dict[str, list[tuple[str, str, str]]] = {}
    for row, pred in zip(rows, predicted):
        key = (pred.get("category", ""), pred.get("color", ""), pred.get("condition", ""))
        by_item.setdefault(row["item_id"], []).append(key)
    consistent = 0
    for keys in by_item.values():
        if len(keys) > 1 and len(set(keys)) == 1:
            consistent += 1
    multi = sum(1 for keys in by_item.values() if len(keys) > 1)
    return {
        "items": len(by_item),
        "multi_view_items": multi,
        "consistent_multi_view": consistent,
        "rate": consistent / multi if multi else 0.0,
    }
