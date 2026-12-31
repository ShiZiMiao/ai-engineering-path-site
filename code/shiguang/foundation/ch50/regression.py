"""Version comparison and guardrail decision for chapter 14.

The rule is the chapter's teaching convention, not a platform standard:
``coverage`` and ``overall`` are the primary metrics; ``format``, ``fact`` and
``length`` are guardrails.  Any guardrail regression vetoes a release even if
the composite score improves.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

import metrics


class ItemLike(Protocol):
    """Fields needed by the comparison."""

    eval_id: str
    task_type: str
    input_text: str


CHECK_NAMES = ("format", "fact", "length", "coverage")


def _mean_ci(values: Sequence[float]) -> tuple[float, float, float, float]:
    return metrics.paired_mean_ci(values)


def guardrail_decision(
    overall_low: float,
    coverage_low: float,
    guardrail_stats: dict[str, dict[str, float]],
) -> str:
    """Return ``ship``/``hold``/``rollback`` under the chapter's rule."""
    if any(stats["high"] < 0 for stats in guardrail_stats.values()):
        return "rollback"
    if overall_low > 0 and coverage_low >= 0:
        return "ship"
    return "hold"


def compare(
    items: Sequence[ItemLike],
    outputs: Sequence[dict[str, str]],
    weights: dict[str, float],
    guardrails: Sequence[str] = ("format", "fact", "length"),
    primary: Sequence[str] = ("coverage", "overall"),
) -> tuple[list[dict[str, object]], dict[str, object]]:
    """Compare v1 and v2 item by item and apply the guardrail rule."""
    by_item: dict[str, dict[str, str]] = {}
    for row in outputs:
        by_item.setdefault(row["eval_id"], {})[row["system"]] = row["output"]
    rows: list[dict[str, object]] = []
    v1_rows: list[dict[str, object]] = []
    v2_rows: list[dict[str, object]] = []
    for item in items:
        v1 = by_item[item.eval_id]["v1"]
        v2 = by_item[item.eval_id]["v2"]
        row_v1 = metrics.metric_row(item, v1, weights)
        row_v2 = metrics.metric_row(item, v2, weights)
        v1_rows.append(row_v1)
        v2_rows.append(row_v2)
        rows.append(
            {
                "eval_id": item.eval_id,
                **{f"v1_{name}": row_v1[name] for name in CHECK_NAMES},
                **{f"v2_{name}": row_v2[name] for name in CHECK_NAMES},
                "v1_overall": row_v1["overall"],
                "v2_overall": row_v2["overall"],
                "v1_pass_all": row_v1["pass_all"],
                "v2_pass_all": row_v2["pass_all"],
            }
        )
    b = sum(1 for row in rows if row["v1_pass_all"] and not row["v2_pass_all"])
    c = sum(1 for row in rows if not row["v1_pass_all"] and row["v2_pass_all"])
    pass_diff, pass_se, pass_low, pass_high = metrics.paired_diff_ci(b, c, len(rows))
    overall_diffs = [float(row["v2_overall"]) - float(row["v1_overall"]) for row in rows]
    overall_mean, overall_se, overall_low, overall_high = _mean_ci(overall_diffs)
    coverage_diffs = [float(row["v2_coverage"]) - float(row["v1_coverage"]) for row in rows]
    coverage_mean, coverage_se, coverage_low, coverage_high = _mean_ci(coverage_diffs)
    guardrail_stats: dict[str, dict[str, float]] = {}
    for name in guardrails:
        diffs = [float(row[f"v2_{name}"]) - float(row[f"v1_{name}"]) for row in rows]
        mean, se, low, high = _mean_ci(diffs)
        guardrail_stats[name] = {
            "mean": mean,
            "se": se,
            "low": low,
            "high": high,
        }
    decision = guardrail_decision(overall_low, coverage_low, guardrail_stats)
    summary: dict[str, object] = {
        "n": len(rows),
        "v1": metrics.rates(v1_rows),
        "v2": metrics.rates(v2_rows),
        "pass_all_b": b,
        "pass_all_c": c,
        "pass_all_diff": pass_diff,
        "pass_all_se": pass_se,
        "pass_all_ci": (pass_low, pass_high),
        "overall_mean": overall_mean,
        "overall_se": overall_se,
        "overall_ci": (overall_low, overall_high),
        "coverage_mean": coverage_mean,
        "coverage_se": coverage_se,
        "coverage_ci": (coverage_low, coverage_high),
        "guardrails": guardrail_stats,
        "primary": list(primary),
        "decision": decision,
    }
    return rows, summary


def format_report(summary: dict[str, object]) -> str:
    """Human-readable report for the CLI."""
    v1 = summary["v1"]
    v2 = summary["v2"]
    assert isinstance(v1, dict)
    assert isinstance(v2, dict)
    guardrails = summary["guardrails"]
    assert isinstance(guardrails, dict)
    lines = [
        "第 14 章的版本比较规则（教学口径，不是平台规则）",
        f"n={summary['n']}",
        "指标        v1       v2      差值",
        (
            f"format     {metrics.pct(v1['format']):>6}  {metrics.pct(v2['format']):>6}  "
            f"{100 * (v2['format'] - v1['format']):+.1f}pp"
        ),
        (
            f"fact       {metrics.pct(v1['fact']):>6}  {metrics.pct(v2['fact']):>6}  "
            f"{100 * (v2['fact'] - v1['fact']):+.1f}pp"
        ),
        (
            f"length     {metrics.pct(v1['length']):>6}  {metrics.pct(v2['length']):>6}  "
            f"{100 * (v2['length'] - v1['length']):+.1f}pp"
        ),
        (
            f"coverage   {metrics.pct(v1['coverage']):>6}  {metrics.pct(v2['coverage']):>6}  "
            f"{100 * (v2['coverage'] - v1['coverage']):+.1f}pp"
        ),
        (
            f"overall    {v1['overall']:>6.3f}  {v2['overall']:>6.3f}  "
            f"{summary['overall_mean']:+.3f}  95% CI "
            f"[{summary['overall_ci'][0]:+.3f}, {summary['overall_ci'][1]:+.3f}]"
        ),
        (
            f"pass_all   {metrics.pct(v1['pass_all']):>6}  {metrics.pct(v2['pass_all']):>6}  "
            f"{summary['pass_all_diff']:+.3f}  95% CI "
            f"[{summary['pass_all_ci'][0]:+.3f}, {summary['pass_all_ci'][1]:+.3f}]"
        ),
        "护栏（差值 95% CI 上界 < 0 即判退化）：",
    ]
    for name, stats in guardrails.items():
        lines.append(
            f"  {name:<8} {stats['mean']:+.3f}  [{stats['low']:+.3f}, {stats['high']:+.3f}]"
        )
    lines.append(f"结论：{summary['decision']}（ship/hold/rollback）")
    return "\n".join(lines)
