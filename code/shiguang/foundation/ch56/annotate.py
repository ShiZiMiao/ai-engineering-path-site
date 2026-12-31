"""Constructed annotation simulation and agreement report for chapter 20.

A1/A2 are simulated labelers, not real annotators. They label every image,
disagree on boundary cases, and an adjudicator turns disputes into ``gold``.
``--labelers`` can replace the simulation with two reader-supplied CSVs.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

import numpy as np

from config import CATEGORIES, COLORS, CONDITIONS, COST, SEEDS
from data import FONT_5X7, load_images, load_items
from metrics import cohen_kappa

DIMS = ("category", "color", "condition", "text")


def _corrupt_text(text: str, rng: np.random.Generator) -> str:
    if not text:
        return ""
    chars = list(text)
    index = int(rng.integers(0, len(chars)))
    choices = [c for c in FONT_5X7 if c != chars[index]]
    chars[index] = str(rng.choice(choices))
    return "".join(chars)


def _other(values: list[str], truth: str, rng: np.random.Generator) -> str:
    choices = [v for v in values if v != truth]
    return str(rng.choice(choices))


def simulate_labeler(
    image_rows: list[dict[str, str]],
    item_map: dict[str, dict[str, str]],
    labeler: str,
    seed: int = SEEDS["label"],
) -> list[dict[str, str]]:
    """Return one label row per image for a constructed labeler."""
    rng = np.random.default_rng(seed + (0 if labeler == "A1" else 1))
    labels: list[dict[str, str]] = []
    for row in image_rows:
        item = item_map[row["item_id"]]
        truth = {
            "category": item["category"],
            "color": item["color"],
            "condition": item["condition"],
            "text": item["text"],
        }
        pred = dict(truth)
        if rng.random() < 0.03:
            pred["category"] = _other(CATEGORIES, truth["category"], rng)
        color_error = 0.06 if row["lighting"] == "neutral" else 0.12
        if rng.random() < color_error:
            if truth["color"] == "灰色":
                pred["color"] = str(rng.choice(["蓝色", "红色"]))
            elif truth["color"] == "蓝色":
                pred["color"] = str(rng.choice(["灰色", "红色"]))
            else:
                pred["color"] = _other(COLORS, truth["color"], rng)
        if labeler == "A1":
            condition_error = 0.25 if truth["condition"] == "九成新" else 0.05
        else:
            condition_error = 0.05 if truth["condition"] == "九成新" else 0.20
        if rng.random() < condition_error:
            pred["condition"] = _other(CONDITIONS, truth["condition"], rng)
        if truth["text"] and rng.random() < 0.07:
            pred["text"] = _corrupt_text(truth["text"], rng)
        pred["image_id"] = row["image_id"]
        pred["item_id"] = row["item_id"]
        pred["labeler"] = labeler
        labels.append(pred)
    return labels


def load_labeler_csv(path: Path) -> list[dict[str, str]]:
    """Read one labeler CSV: image_id + category/color/condition/text."""
    with Path(path).open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    required = {"image_id", "category", "color", "condition", "text"}
    if not rows or not required.issubset(rows[0]):
        raise ValueError(f"{path} must contain columns {sorted(required)}")
    return rows


def agreement(
    image_rows: list[dict[str, str]],
    a1: list[dict[str, str]],
    a2: list[dict[str, str]],
    item_map: dict[str, dict[str, str]],
) -> dict[str, Any]:
    """Per-dimension raw agreement, kappa, disputes, and gold-vs-truth."""
    if len(a1) != len(a2) or len(a1) != len(image_rows):
        raise ValueError("label rows must align with images")
    report: dict[str, Any] = {"n": len(image_rows), "dims": {}, "disputes": 0}
    for dim in DIMS:
        if dim == "text":
            indices = [i for i, row in enumerate(image_rows) if item_map[row["item_id"]]["text"]]
        else:
            indices = list(range(len(image_rows)))
        if not indices:
            report["dims"][dim] = {"n": 0, "raw_agreement": 0.0, "kappa": 0.0}
            continue
        left = [a1[i][dim] for i in indices]
        right = [a2[i][dim] for i in indices]
        raw = sum(1 for x, y in zip(left, right) if x == y) / len(left)
        report["dims"][dim] = {
            "n": len(indices),
            "raw_agreement": raw,
            "kappa": cohen_kappa(left, right),
        }
    dispute_flags = [any(a1[i][dim] != a2[i][dim] for dim in DIMS) for i in range(len(image_rows))]
    report["disputes"] = sum(dispute_flags)
    report["dispute_rate"] = report["disputes"] / len(image_rows)
    return report


def adjudicate(
    image_rows: list[dict[str, str]],
    item_map: dict[str, dict[str, str]],
    a1: list[dict[str, str]],
    a2: list[dict[str, str]],
) -> tuple[list[dict[str, str]], dict[str, Any]]:
    """Resolve disputes to gold; in the simulation the adjudicator uses truth."""
    gold: list[dict[str, str]] = []
    guide_gaps = 0
    for row, left, right in zip(image_rows, a1, a2):
        item = item_map[row["item_id"]]
        truth = {
            "category": item["category"],
            "color": item["color"],
            "condition": item["condition"],
            "text": item["text"],
        }
        out = {
            "image_id": row["image_id"],
            "item_id": row["item_id"],
            "split": row["split"],
            "dispute": int(any(left[dim] != right[dim] for dim in DIMS)),
            "guide_gap": 0,
        }
        for dim in DIMS:
            if left[dim] == right[dim]:
                out[f"gold_{dim}"] = left[dim]
            else:
                out[f"gold_{dim}"] = truth[dim]
                if truth[dim] != left[dim] and truth[dim] != right[dim]:
                    out["guide_gap"] = 1
        guide_gaps += out["guide_gap"]
        gold.append(out)
    gold_vs_truth: dict[str, Any] = {"dims": {}, "joint": 0.0}
    for dim in DIMS:
        if dim == "text":
            indices = [i for i, item in enumerate(image_rows) if item_map[item["item_id"]]["text"]]
        else:
            indices = list(range(len(gold)))
        if not indices:
            gold_vs_truth["dims"][dim] = 0.0
            continue
        hits = sum(
            1 for i in indices if gold[i][f"gold_{dim}"] == item_map[image_rows[i]["item_id"]][dim]
        )
        gold_vs_truth["dims"][dim] = hits / len(indices)
    joint_hits = sum(
        1
        for row, item in zip(gold, image_rows)
        if all(row[f"gold_{dim}"] == item_map[item["item_id"]][dim] for dim in DIMS)
    )
    gold_vs_truth["joint"] = joint_hits / len(gold)
    gold_vs_truth["guide_gaps"] = guide_gaps
    return gold, gold_vs_truth


def run_annotate(
    data_dir: Path,
    out_dir: Path,
    labelers: tuple[Path, Path] | None = None,
    seed: int = SEEDS["label"],
) -> dict[str, Any]:
    """Simulate or load two labelers, compute agreement, write gold and cost."""
    image_rows = load_images(data_dir)
    item_map = {item["item_id"]: item for item in load_items(data_dir)}
    if labelers:
        a1 = load_labeler_csv(labelers[0])
        a2 = load_labeler_csv(labelers[1])
        a1.sort(key=lambda row: row["image_id"])
        a2.sort(key=lambda row: row["image_id"])
        image_rows.sort(key=lambda row: row["image_id"])
    else:
        a1 = simulate_labeler(image_rows, item_map, "A1", seed)
        a2 = simulate_labeler(image_rows, item_map, "A2", seed)
    report = agreement(image_rows, a1, a2, item_map)
    gold, gold_vs_truth = adjudicate(image_rows, item_map, a1, a2)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    rows: list[dict[str, Any]] = []
    for image, left, right, g in zip(image_rows, a1, a2, gold):
        rows.append(
            {
                "image_id": image["image_id"],
                "item_id": image["item_id"],
                "split": image["split"],
                "A1_category": left["category"],
                "A1_color": left["color"],
                "A1_condition": left["condition"],
                "A1_text": left["text"],
                "A2_category": right["category"],
                "A2_color": right["color"],
                "A2_condition": right["condition"],
                "A2_text": right["text"],
                "gold_category": g["gold_category"],
                "gold_color": g["gold_color"],
                "gold_condition": g["gold_condition"],
                "gold_text": g["gold_text"],
                "dispute": g["dispute"],
                "guide_gap": g["guide_gap"],
            }
        )
    with (out_dir / "annotation.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    report["gold_vs_truth"] = gold_vs_truth
    report["labelers"] = "csv" if labelers else "constructed A1/A2"
    report["note"] = (
        "Constructed annotation simulation for teaching; not real inter-annotator "
        "agreement. Replace A1/A2 with --labelers for a real double-labeling run."
    )
    (out_dir / "agreement.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    cost = {
        "n_images": len(image_rows),
        "n_labelers": 2,
        "sec_per_image_label": COST["sec_per_image_label"],
        "sec_per_dispute": COST["sec_per_dispute"],
        "disputes": report["disputes"],
        "label_hours": len(image_rows) * 2 * COST["sec_per_image_label"] / 3600.0,
        "adjudication_hours": report["disputes"] * COST["sec_per_dispute"] / 3600.0,
    }
    cost["total_hours"] = cost["label_hours"] + cost["adjudication_hours"]
    (out_dir / "annotation_cost.json").write_text(
        json.dumps(cost, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return {"agreement": report, "cost": cost}
