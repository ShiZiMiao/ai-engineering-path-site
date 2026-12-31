"""OCR-lite: a simplified detect -> segment -> match pipeline for teaching.

This is not a real OCR engine. It segments a three-character label and matches
5x7 glyph templates (averaged from the train split, with the font as fallback).
It is meant to show where rotation, blur, and contrast break the pipeline.
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

import numpy as np

from data import FONT_5X7, load_image, load_ocr_rows

ALLOWED = set("KB87129")


def _templates() -> dict[str, np.ndarray]:
    return {
        char: np.array([[bit == "1" for bit in line] for line in rows])
        for char, rows in FONT_5X7.items()
    }


def _bbox(mask: np.ndarray) -> tuple[int, int, int, int] | None:
    ys, xs = np.where(mask)
    if len(ys) == 0:
        return None
    return int(ys.min()), int(ys.max()) + 1, int(xs.min()), int(xs.max()) + 1


def _segments(mask: np.ndarray) -> list[tuple[int, int]]:
    columns = mask.any(axis=0)
    groups: list[tuple[int, int]] = []
    start = None
    for i, active in enumerate(columns):
        if active and start is None:
            start = i
        elif not active and start is not None:
            if i - start >= 2:
                groups.append((start, i))
            start = None
    if start is not None and len(columns) - start >= 2:
        groups.append((start, len(columns)))
    return groups


def _glyph_crops(image: np.ndarray, threshold: int = 100) -> list[np.ndarray]:
    gray = image.astype(np.float32).mean(axis=2)
    mask = gray[:36] < threshold
    box = _bbox(mask)
    if box is None:
        return []
    y0, y1, x0, x1 = box
    crop = mask[y0:y1, x0:x1]
    if crop.shape[0] < 6 or crop.shape[1] < 6:
        return []
    return [crop[:, start:end] for start, end in _segments(crop)[:3]]


def _ink_crop(glyph: np.ndarray) -> np.ndarray:
    ys, xs = np.where(glyph)
    if len(ys) == 0:
        return glyph
    return glyph[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1]


def _resize_binary(glyph: np.ndarray) -> np.ndarray:
    h, w = glyph.shape
    if h == 0 or w == 0:
        return np.zeros((7, 5), dtype=bool)
    ys = np.linspace(0, h - 1, 7).astype(int)
    xs = np.linspace(0, w - 1, 5).astype(int)
    return glyph[np.ix_(ys, xs)]


def _match(glyph: np.ndarray, templates: dict[str, np.ndarray]) -> str:
    best_char, best_distance = "?", 10**9
    glyph = _resize_binary(_ink_crop(glyph))
    for char, template in templates.items():
        normalized = _resize_binary(_ink_crop(template))
        distance = int(np.abs(glyph.astype(int) - normalized.astype(int)).sum())
        if distance < best_distance:
            best_char, best_distance = char, distance
    return best_char


def build_templates(rows: list[dict[str, Any]]) -> dict[str, np.ndarray]:
    """Average clean train glyphs per character; fall back to the font.

    Rows with degradation metadata are filtered to rotation=0, blur=0,
    contrast=1.0. In-memory test rows without those keys are used as-is.
    """
    bank: dict[str, list[np.ndarray]] = {char: [] for char in FONT_5X7}
    for row in rows:
        if "rotation_deg" in row:
            clean = (
                int(row["rotation_deg"]) == 0
                and int(row["blur"]) == 0
                and float(row["contrast"]) >= 0.99
            )
            if not clean:
                continue
        image = row.get("image")
        if image is None:
            image = load_image(row["path"], 64)
        glyphs = _glyph_crops(image)
        if len(glyphs) != len(row["text"]):
            continue
        for char, glyph in zip(row["text"], glyphs):
            if char in bank:
                bank[char].append(_resize_binary(_ink_crop(glyph)))
    templates: dict[str, np.ndarray] = {}
    font = _templates()
    for char, items in bank.items():
        if len(items) >= 3:
            templates[char] = np.mean(np.stack(items), axis=0) >= 0.5
        else:
            templates[char] = font[char]
    return templates


def read_text(
    image: np.ndarray, threshold: int = 100, templates: dict[str, np.ndarray] | None = None
) -> str:
    """Recognize up to three characters from the top label area."""
    glyphs = _glyph_crops(image, threshold)
    if not glyphs:
        return ""
    templates = _templates() if templates is None else templates
    chars = []
    for glyph in glyphs:
        char = _match(glyph, templates)
        chars.append(char if char in ALLOWED else "?")
    return "".join(chars)


def _group_accuracy(
    rows: list[dict[str, Any]], predictions: list[str], key: str
) -> dict[str, float]:
    values = sorted({row[key] for row in rows})
    out = {}
    for value in values:
        index = [i for i, row in enumerate(rows) if row[key] == value]
        out[str(value)] = float(np.mean([predictions[i] == rows[i]["text"] for i in index]))
    return out


def _image(row: dict[str, Any]) -> np.ndarray:
    image = row.get("image")
    return image if image is not None else load_image(row["path"], 64)


def _group_counts(rows: list[dict[str, Any]], key: str) -> dict[str, int]:
    values = sorted({row[key] for row in rows})
    return {str(value): sum(1 for row in rows if row[key] == value) for value in values}


def evaluate_ocr_rows(
    train: list[dict[str, Any]], val: list[dict[str, Any]], test: list[dict[str, Any]]
) -> dict[str, Any]:
    if not test:
        raise ValueError("OCR test split is empty")
    templates = build_templates(train)
    best_threshold, best_val = 100, -1.0
    for threshold in (60, 80, 100, 120, 140):
        predictions = [read_text(_image(row), threshold, templates) for row in val]
        score = float(np.mean([p == row["text"] for p, row in zip(predictions, val)]))
        if score > best_val:
            best_threshold, best_val = threshold, score
    predictions = [read_text(_image(row), best_threshold, templates) for row in test]
    return {
        "threshold": best_threshold,
        "val_exact_match": best_val,
        "test_exact_match": float(np.mean([p == row["text"] for p, row in zip(predictions, test)])),
        "test_images": len(test),
        "train_images": len(train),
        "by_rotation": _group_accuracy(test, predictions, "rotation_deg"),
        "by_blur": _group_accuracy(test, predictions, "blur"),
        "by_contrast": _group_accuracy(test, predictions, "contrast"),
        "n_by_rotation": _group_counts(test, "rotation_deg"),
        "n_by_blur": _group_counts(test, "blur"),
        "n_by_contrast": _group_counts(test, "contrast"),
        "predictions": predictions,
        "note": "simplified template-matching pipeline, not a real OCR engine",
    }


def run_ocr(
    config: dict[str, Any], data_dir: Path, results_dir: Path, smoke: bool = False
) -> dict[str, Any]:
    train = load_ocr_rows(data_dir, "train")
    val = load_ocr_rows(data_dir, "val")
    test = load_ocr_rows(data_dir, "test")
    if smoke:
        val = val[:8]
        test = test[:10]
    report = evaluate_ocr_rows(train, val, test)
    predictions = report.pop("predictions")
    results_dir.mkdir(parents=True, exist_ok=True)
    with (results_dir / "ocr_predictions.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["ocr_id", "text", "pred", "correct", "rotation_deg", "blur", "contrast"])
        for row, pred in zip(test, predictions):
            writer.writerow(
                [
                    row["ocr_id"],
                    row["text"],
                    pred,
                    int(pred == row["text"]),
                    row["rotation_deg"],
                    row["blur"],
                    row["contrast"],
                ]
            )
    return report
