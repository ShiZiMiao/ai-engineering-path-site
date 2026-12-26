"""A deliberately biased stub judge for chapter 14.

The stub sees format, selling-point count and length, but not factuality.
Position and format biases are designed; length is only a descriptive grouping
(the chapter does not claim a stable length effect), and self-preference is
named but not measured.  Every number produced here is a construct, not a real
model reading.
"""

from __future__ import annotations

import hashlib
from collections.abc import Sequence
from typing import Protocol

import checks
import metrics


class ItemLike(Protocol):
    """Fields needed by the stub judge."""

    eval_id: str
    task_type: str
    input_text: str


def _bucket(key: str, salt: str) -> int:
    digest = hashlib.sha256(f"{key}:{salt}".encode("utf-8")).hexdigest()
    return int(digest[:8], 16) % 100


def stub_score(item: ItemLike, text: str) -> float:
    """Format (2) + selling points (0-3) + within length (1); no fact check."""
    fmt = 2.0 if checks.format_ok(item.task_type, text) else 0.0
    points = float(checks.coverage_count(text))
    length = 1.0 if checks.length_ok(item.task_type, text) else 0.0
    return fmt + points + length


def judge_pair(
    item: ItemLike,
    output_v1: str,
    output_v2: str,
    order: str = "ab",
    position_bias: float = 0.15,
) -> str:
    """Return ``v1``/``v2``/``tie`` for one pairwise judgement.

    ``order="ab"`` shows v1 first; ``order="ba"`` shows v2 first.  With
    probability ``position_bias`` the stub picks the first answer regardless
    of its score, which creates order-dependent flips.
    """
    if order not in {"ab", "ba"}:
        raise ValueError("order must be 'ab' or 'ba'")
    first, second = (output_v1, output_v2) if order == "ab" else (output_v2, output_v1)
    first_name, second_name = ("v1", "v2") if order == "ab" else ("v2", "v1")
    if _bucket(item.eval_id, f"judge:{order}") < int(position_bias * 100):
        return first_name
    score_first = stub_score(item, first)
    score_second = stub_score(item, second)
    if score_first > score_second:
        return first_name
    if score_first < score_second:
        return second_name
    return "tie"


def run_judge(
    items: Sequence[ItemLike],
    outputs: Sequence[dict[str, str]],
    preferences: Sequence[dict[str, str]],
    double_labels: Sequence[dict[str, str]],
    position_bias: float = 0.15,
) -> tuple[list[dict[str, str]], dict[str, float]]:
    """Run both orders for every pair and compare with human labels."""
    by_item: dict[str, dict[str, str]] = {}
    for row in outputs:
        by_item.setdefault(row["eval_id"], {})[row["system"]] = row["output"]
    human = {row["eval_id"]: row["human_choice"] for row in preferences}
    human2 = {row["eval_id"]: row["human2_choice"] for row in double_labels}
    rows: list[dict[str, str]] = []
    judge_ab: list[str] = []
    judge_ba: list[str] = []
    human1: list[str] = []
    for item in items:
        v1 = by_item[item.eval_id]["v1"]
        v2 = by_item[item.eval_id]["v2"]
        first = judge_pair(item, v1, v2, order="ab", position_bias=position_bias)
        second = judge_pair(item, v1, v2, order="ba", position_bias=position_bias)
        judge_ab.append(first)
        judge_ba.append(second)
        human1.append(human[item.eval_id])
        rows.append(
            {
                "eval_id": item.eval_id,
                "judge_ab": first,
                "judge_ba": second,
                "human_choice": human[item.eval_id],
                "flip": "true" if first != second else "false",
                "len_v1": str(len(v1)),
                "len_v2": str(len(v2)),
                "format_v1": "true" if checks.format_ok(item.task_type, v1) else "false",
                "format_v2": "true" if checks.format_ok(item.task_type, v2) else "false",
            }
        )
    n = len(rows)
    agreement = sum(1 for a, b in zip(judge_ab, human1, strict=True) if a == b) / n if n else 0.0
    _, _, kappa = metrics.cohen_kappa(judge_ab, human1)
    flips = sum(1 for first, second in zip(judge_ab, judge_ba, strict=True) if first != second)
    double_pairs = [
        (human[item.eval_id], human2[item.eval_id]) for item in items if item.eval_id in human2
    ]
    if double_pairs:
        human_a = [pair[0] for pair in double_pairs]
        human_b = [pair[1] for pair in double_pairs]
        human_agreement = sum(1 for a, b in zip(human_a, human_b, strict=True) if a == b)
        human_agreement /= len(double_pairs)
        _, _, human_kappa = metrics.cohen_kappa(human_a, human_b)
    else:
        human_agreement = 0.0
        human_kappa = 0.0
    summary = {
        "n": float(n),
        "agreement": agreement,
        "kappa": kappa,
        "flip_rate": flips / n if n else 0.0,
        "human_agreement": human_agreement,
        "human_kappa": human_kappa,
        "judge_v2_rate": sum(1 for value in judge_ab if value == "v2") / n if n else 0.0,
        "human_v2_rate": sum(1 for value in human1 if value == "v2") / n if n else 0.0,
    }
    longer = [row for row in rows if int(row["len_v2"]) > int(row["len_v1"])]
    shorter = [row for row in rows if int(row["len_v2"]) < int(row["len_v1"])]
    v1_format_fail = [row for row in rows if row["format_v1"] == "false"]
    v2_format_fail = [row for row in rows if row["format_v2"] == "false"]

    def _v2_rate(subset: list[dict[str, str]]) -> float:
        if not subset:
            return 0.0
        return sum(1 for row in subset if row["judge_ab"] == "v2") / len(subset)

    summary.update(
        {
            "n_v2_longer": float(len(longer)),
            "n_v2_shorter": float(len(shorter)),
            "judge_v2_when_v2_longer": _v2_rate(longer),
            "judge_v2_when_v2_shorter": _v2_rate(shorter),
            "judge_v2_when_v1_format_fail": _v2_rate(v1_format_fail),
            "judge_v2_when_v2_format_fail": _v2_rate(v2_format_fail),
            "n_v1_format_fail": float(len(v1_format_fail)),
            "n_v2_format_fail": float(len(v2_format_fail)),
        }
    )
    return rows, summary


def format_summary(summary: dict[str, float]) -> str:
    """Human-readable summary for the CLI."""

    def _group(label: str, rate_key: str, n_key: str) -> str:
        count = int(summary[n_key])
        if count <= 0:
            return f"{label}=无样本"
        return f"{label}={metrics.pct(summary[rate_key])} (n={count})"

    return (
        "构造示例（stub judge，不是真实模型输出）\n"
        f"n={int(summary['n'])}  judge-human agreement={metrics.pct(summary['agreement'])}  "
        f"kappa={summary['kappa']:.3f}  order flip={metrics.pct(summary['flip_rate'])}\n"
        f"human-human agreement={metrics.pct(summary['human_agreement'])}  "
        f"kappa={summary['human_kappa']:.3f}\n"
        f"judge 选 v2={metrics.pct(summary['judge_v2_rate'])}  "
        f"人选 v2={metrics.pct(summary['human_v2_rate'])}\n"
        f"{_group('v2 更长时 judge 选 v2', 'judge_v2_when_v2_longer', 'n_v2_longer')}；"
        f"{_group('v2 更短时', 'judge_v2_when_v2_shorter', 'n_v2_shorter')}\n"
        f"{_group('v1 格式失败时 judge 选 v2', 'judge_v2_when_v1_format_fail', 'n_v1_format_fail')}；"
        f"{_group('v2 格式失败时 judge 选 v2', 'judge_v2_when_v2_format_fail', 'n_v2_format_fail')}"
    )
