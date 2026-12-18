"""Small statistics for the chapter 14 evaluation experiments.

Wilson intervals and Cohen's kappa are written out; NumPy is used only for
means and standard deviations.  The paired difference interval is the closed
form for two correlated proportions (McNemar-style counts).
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Sequence

import numpy as np

import checks

CHECK_NAMES = ("format", "fact", "length", "coverage")


def wilson_ci(successes: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Wilson score interval for one proportion."""
    if n <= 0:
        return (0.0, 1.0)
    return wilson_ci_p(successes / n, n, z=z)


def wilson_ci_p(p: float, n: int, z: float = 1.96) -> tuple[float, float]:
    """Wilson score interval from a proportion ``p`` and sample size ``n``."""
    if n <= 0:
        return (0.0, 1.0)
    denominator = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denominator
    half = z * math.sqrt(p * (1.0 - p) / n + z * z / (4.0 * n * n)) / denominator
    return (max(0.0, center - half), min(1.0, center + half))


def paired_diff_ci(b: int, c: int, n: int, z: float = 1.96) -> tuple[float, float, float, float]:
    """Paired difference ``(c - b) / n`` with a closed-form interval.

    ``b`` counts items where system 1 passes and system 2 fails; ``c`` counts
    the opposite.  The interval is for ``p2 - p1``.
    """
    if n <= 0:
        return (0.0, 0.0, 0.0, 0.0)
    diff = (c - b) / n
    variance = (b + c - (c - b) ** 2 / n) / (n * n)
    se = math.sqrt(max(variance, 0.0))
    return (diff, se, diff - z * se, diff + z * se)


def paired_mean_ci(diffs: Sequence[float], z: float = 1.96) -> tuple[float, float, float, float]:
    """Mean paired difference and normal-approximation interval."""
    if not diffs:
        return (0.0, 0.0, 0.0, 0.0)
    array = np.asarray(diffs, dtype=float)
    mean = float(np.mean(array))
    sd = float(np.std(array, ddof=1)) if len(array) > 1 else 0.0
    se = sd / math.sqrt(len(array)) if len(array) else 0.0
    return (mean, se, mean - z * se, mean + z * se)


def cohen_kappa(
    labels_a: Sequence[str],
    labels_b: Sequence[str],
    categories: Sequence[str] = ("v1", "v2", "tie"),
) -> tuple[float, float, float]:
    """Cohen's kappa for two raters; returns ``(p_o, p_e, kappa)``."""
    if len(labels_a) != len(labels_b) or not labels_a:
        return (0.0, 0.0, 0.0)
    n = len(labels_a)
    observed = sum(1 for a, b in zip(labels_a, labels_b, strict=True) if a == b) / n
    row = {category: 0 for category in categories}
    column = {category: 0 for category in categories}
    for a, b in zip(labels_a, labels_b, strict=True):
        row[a] = row.get(a, 0) + 1
        column[b] = column.get(b, 0) + 1
    expected = sum(row[category] * column[category] for category in categories) / (n * n)
    if math.isclose(1.0 - expected, 0.0):
        return (observed, expected, 0.0)
    kappa = (observed - expected) / (1.0 - expected)
    return (observed, expected, kappa)


def metric_row(item: checks.ItemLike, output: str, weights: dict[str, float]) -> dict[str, object]:
    """One row with four booleans, overall score and strict pass."""
    result = checks.check_all(
        item,
        output,
        instruction_text=str(getattr(item, "prompt", "")),
    )
    row: dict[str, object] = {"eval_id": getattr(item, "eval_id", "")}
    for name in CHECK_NAMES:
        row[name] = result[name]
    row["overall"] = checks.overall(result, weights)
    row["pass_all"] = checks.pass_all(result)
    return row


def rates(rows: Iterable[dict[str, object]]) -> dict[str, float]:
    """Per-check, overall and strict pass rates for a list of metric rows."""
    materialized = list(rows)
    n = len(materialized)
    if n == 0:
        return {name: 0.0 for name in (*CHECK_NAMES, "overall", "pass_all")}
    result: dict[str, float] = {}
    for name in CHECK_NAMES:
        result[name] = sum(1 for row in materialized if row[name]) / n
    result["overall"] = sum(float(row["overall"]) for row in materialized) / n
    result["pass_all"] = sum(1 for row in materialized if row["pass_all"]) / n
    return result


def counts(rows: Iterable[dict[str, object]], name: str) -> int:
    """Count truthy rows for one metric name."""
    return sum(1 for row in rows if row[name])


def pct(value: float) -> str:
    """Format a rate as a percentage with one decimal."""
    return f"{100.0 * value:.1f}%"
