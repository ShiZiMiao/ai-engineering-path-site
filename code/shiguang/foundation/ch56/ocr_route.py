"""Rule-based text reader for the P3 text subset.

This is a simplified 5x7 template reader, not a real OCR engine. It crops the
label plate, segments three character slots, and matches fixed templates. It is
self-contained and deliberately fails on blur/rotation.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

import numpy as np

from data import FONT_5X7, load_gold, load_image, load_images, load_items

PLATE = (56, 72, 94, 92)
SLOTS = [(59, 76), (71, 76), (83, 76)]
CHAR_W, CHAR_H = 10, 14
WHITELIST = set(FONT_5X7)


def _template(char: str) -> np.ndarray:
    pattern = FONT_5X7[char]
    grid = np.array([[1 if bit == "1" else 0 for bit in row] for row in pattern], dtype=np.uint8)
    return np.kron(grid, np.ones((2, 2), dtype=np.uint8))


TEMPLATES = {char: _template(char) for char in FONT_5X7}


def _crop(image: np.ndarray, x: int, y: int, w: int, h: int) -> np.ndarray:
    return image[y : y + h, x : x + w]


def _ink(crop: np.ndarray) -> np.ndarray:
    gray = crop.astype(np.float32).mean(axis=2)
    return (gray < 110).astype(np.uint8)


def _distance(crop: np.ndarray, template: np.ndarray) -> int:
    ink = _ink(crop)
    if ink.shape != template.shape:
        return 10**6
    return int(np.abs(ink.astype(np.int16) - template.astype(np.int16)).sum())


def read_text(path: str | Path) -> str:
    """Return the three-character string, or "" if any slot is too uncertain."""
    image = load_image(path)
    chars = []
    for x, y in SLOTS:
        crop = _crop(image, x, y, CHAR_W, CHAR_H)
        scores = {char: _distance(crop, template) for char, template in TEMPLATES.items()}
        best = min(scores, key=scores.get)
        if scores[best] > 22:
            return ""
        chars.append(best)
    text = "".join(chars)
    if len(text) != 3 or any(char not in WHITELIST for char in text):
        return ""
    return text


def _char_accuracy(truth: str, pred: str) -> float:
    if not pred or len(pred) != len(truth):
        return 0.0
    return sum(1 for a, b in zip(truth, pred) if a == b) / len(truth)


def evaluate_ocr(data_dir: Path, out_dir: Path, gold_path: Path | None = None) -> dict[str, Any]:
    """Evaluate the rule reader on images whose gold text field is non-empty."""
    images = load_images(data_dir)
    items = {row["item_id"]: row for row in load_items(data_dir)}
    gold = load_gold(gold_path) if gold_path is not None else {}
    rows: list[dict[str, Any]] = []
    for image in images:
        truth = gold.get(image["image_id"], {}).get("text", items[image["item_id"]]["text"])
        if not truth:
            continue
        pred = read_text(image["path"])
        rows.append(
            {
                "image_id": image["image_id"],
                "item_id": image["item_id"],
                "split": image["split"],
                "blur": image["blur"],
                "lighting": image["lighting"],
                "occlusion": image["occlusion"],
                "truth": truth,
                "pred": pred,
                "exact": int(pred == truth),
                "char_acc": _char_accuracy(truth, pred),
            }
        )
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    with (out_dir / "ocr_predictions.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    test = [row for row in rows if row["split"] == "test"]
    by_blur: dict[str, dict[str, float | int]] = {}
    for row in test:
        key = str(row["blur"])
        bucket = by_blur.setdefault(key, {"n": 0, "exact": 0.0, "char_acc": 0.0})
        bucket["n"] += 1
        bucket["exact"] += row["exact"]
        bucket["char_acc"] += row["char_acc"]
    for bucket in by_blur.values():
        bucket["exact"] = bucket["exact"] / bucket["n"]
        bucket["char_acc"] = bucket["char_acc"] / bucket["n"]
    payload = {
        "n_images": len(rows),
        "n_test": len(test),
        "test_exact": sum(row["exact"] for row in test) / len(test) if test else 0.0,
        "test_char_acc": sum(row["char_acc"] for row in test) / len(test) if test else 0.0,
        "by_blur": by_blur,
        "note": "Rule-based 5x7 reader; simplified pipeline, not a real OCR engine.",
    }
    (out_dir / "ocr.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return payload
