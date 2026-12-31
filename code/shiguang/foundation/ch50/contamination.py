"""Contamination injection and detection for chapter 14.

The training pool is synthetic.  A fixed number of evaluation items are copied
into it (exact) or lightly edited (near duplicate); the detector uses exact
substring and character 5-gram containment.  The memorizer stub then shows how
leaked items inflate a score.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

import metrics
import systems


class ItemLike(Protocol):
    """Fields used by the contamination demo."""

    eval_id: str
    task_type: str
    input_text: str


def char_ngrams(text: str, n: int = 5) -> set[str]:
    """Character n-grams of ``text`` (spaces included)."""
    if len(text) < n:
        return {text}
    return {text[index : index + n] for index in range(len(text) - n + 1)}


def containment(item_text: str, doc_text: str, n: int = 5) -> float:
    """Fraction of the item's character n-grams that appear in the document."""
    item_grams = char_ngrams(item_text, n)
    if not item_grams:
        return 0.0
    return len(item_grams & char_ngrams(doc_text, n)) / len(item_grams)


def detect(
    items: Sequence[ItemLike],
    docs: Sequence[dict[str, str]],
    threshold: float = 0.7,
) -> dict[str, dict[str, object]]:
    """Flag evaluation items whose text appears in the training pool.

    The 0.7 threshold is a teaching choice for short synthetic items; real
    corpora need a length-aware threshold and a false-positive audit.
    """
    doc_grams = [char_ngrams(doc["text"]) for doc in docs]
    result: dict[str, dict[str, object]] = {}
    for item in items:
        exact = False
        near = False
        doc_ids: list[str] = []
        item_grams = char_ngrams(item.input_text)
        for index, doc in enumerate(docs):
            if item.input_text in doc["text"]:
                exact = True
                doc_ids.append(doc["doc_id"])
                continue
            if len(item_grams) < 2:
                continue
            overlap = len(item_grams & doc_grams[index]) / len(item_grams)
            if overlap >= threshold:
                near = True
                doc_ids.append(doc["doc_id"])
        result[item.eval_id] = {
            "exact": exact,
            "near": near and not exact,
            "doc_ids": doc_ids,
            "flagged": exact or near,
        }
    return result


def score_compare(
    items: Sequence[ItemLike],
    outputs: Sequence[dict[str, str]],
    leaked_ids: set[str],
    weights: dict[str, float],
) -> tuple[list[dict[str, object]], dict[str, object]]:
    """Compare the memorizer with v1 on all, clean and leaked items."""
    by_item: dict[str, dict[str, str]] = {}
    for row in outputs:
        by_item.setdefault(row["eval_id"], {})[row["system"]] = row["output"]
    all_rows: list[dict[str, object]] = []
    for item in items:
        output = systems.memorizer(item, leaked_ids, by_item[item.eval_id]["v1"])
        all_rows.append(metrics.metric_row(item, output, weights))
    leaked_rows = [
        row for row, item in zip(all_rows, items, strict=True) if item.eval_id in leaked_ids
    ]
    clean_rows = [
        row for row, item in zip(all_rows, items, strict=True) if item.eval_id not in leaked_ids
    ]
    summary: dict[str, object] = {
        "all": metrics.rates(all_rows),
        "clean": metrics.rates(clean_rows),
        "leaked": metrics.rates(leaked_rows),
        "n_all": len(all_rows),
        "n_clean": len(clean_rows),
        "n_leaked": len(leaked_rows),
        "v1_clean": metrics.rates(
            [
                metrics.metric_row(item, by_item[item.eval_id]["v1"], weights)
                for item in items
                if item.eval_id not in leaked_ids
            ]
        ),
    }
    return all_rows, summary


def format_summary(
    summary: dict[str, object],
    detected: dict[str, dict[str, object]],
    injected: set[str],
) -> str:
    """Human-readable summary for the CLI."""
    flagged = {eval_id for eval_id, row in detected.items() if row["flagged"]}
    extra = flagged - injected
    exact = sum(1 for row in detected.values() if row["exact"])
    near = sum(1 for row in detected.values() if row["near"])
    all_rates = summary["all"]
    clean_rates = summary["clean"]
    leaked_rates = summary["leaked"]
    v1_rates = summary["v1_clean"]
    assert isinstance(all_rates, dict)
    assert isinstance(clean_rates, dict)
    assert isinstance(leaked_rates, dict)
    assert isinstance(v1_rates, dict)
    return (
        "污染演示（构造训练池；不是真实模型读数）\n"
        f"注入 {len(injected)} 条（exact+near）；检出 {len(flagged)} 条"
        f"（exact={exact}, near={near}，额外命中={len(extra)}，需人工复核）\n"
        f"memorizer 全部 pass_all={metrics.pct(all_rates['pass_all'])}  "
        f"干净子集={metrics.pct(clean_rates['pass_all'])}  "
        f"泄漏子集={metrics.pct(leaked_rates['pass_all'])}\n"
        f"同干净子集 v1 pass_all={metrics.pct(v1_rates['pass_all'])}"
    )
