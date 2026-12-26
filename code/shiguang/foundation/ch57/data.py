"""Synthetic 32x32 product-like images for chapter 21.

The module draws 1,200 images from 24 attribute combinations
(4 categories x 3 colors x 2 backgrounds), 50 images per combination.
Splits are made by combination, not by image: 18 train / 3 val / 3 test.
No external images, models, or network access are used.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

import numpy as np

from config import (
    BACKGROUND_RGB,
    BACKGROUNDS,
    CATEGORIES,
    COLOR_RGB,
    COLORS,
    HELD_OUT,
    IMAGE_SIZE,
    PER_COMBO,
    SEEDS,
    SPLIT_COMBOS,
    SPLITS,
)


def plan_combos() -> list[dict[str, Any]]:
    """Return the 24 (category, color, background) combinations and splits.

    The six held-out combinations are explicit; the remaining 18 are train.
    Each attribute value must appear in train so that conditioning has a
    chance to learn it. The split is deterministic (no split seed).
    """
    held = {split: set(HELD_OUT[split]) for split in ("val", "test")}
    combos: list[dict[str, Any]] = []
    index = 0
    for category in CATEGORIES:
        for color in COLORS:
            for background in BACKGROUNDS:
                key = (category, color, background)
                split = "train"
                for name in ("val", "test"):
                    if key in held[name]:
                        split = name
                index += 1
                combos.append(
                    {
                        "combo_id": f"C{index:02d}",
                        "category": category,
                        "color": color,
                        "background": background,
                        "split": split,
                    }
                )
    counts = {split: sum(1 for item in combos if item["split"] == split) for split in SPLITS}
    if counts != SPLIT_COMBOS:
        raise ValueError(f"combination split mismatch: {counts} != {SPLIT_COMBOS}")
    for field, values in (
        ("category", CATEGORIES),
        ("color", COLORS),
        ("background", BACKGROUNDS),
    ):
        for value in values:
            if not any(item[field] == value and item["split"] == "train" for item in combos):
                raise ValueError(f"{field}={value} does not appear in train")
    for split in ("val", "test"):
        found = {
            (item["category"], item["color"], item["background"])
            for item in combos
            if item["split"] == split
        }
        if found != held[split]:
            raise ValueError(f"{split} held-out combinations mismatch")
    return combos


def plan_images(per_combo: int = PER_COMBO) -> list[dict[str, Any]]:
    """Return one row per image, with a stable ID and relative path."""
    if per_combo <= 0:
        raise ValueError("per_combo must be positive")
    rows: list[dict[str, Any]] = []
    index = 0
    for combo in plan_combos():
        for _ in range(per_combo):
            index += 1
            rows.append(
                {
                    "image_id": f"DF{index:04d}",
                    "combo_id": combo["combo_id"],
                    "category": combo["category"],
                    "color": combo["color"],
                    "background": combo["background"],
                    "split": combo["split"],
                    "path": f"images/DF{index:04d}.png",
                }
            )
    return rows


def _rect(
    img: np.ndarray,
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    color: tuple[int, int, int],
    alpha: float = 1.0,
) -> None:
    height, width = img.shape[:2]
    left = max(0, int(np.floor(min(x0, x1))))
    right = min(width, int(np.ceil(max(x0, x1))))
    top = max(0, int(np.floor(min(y0, y1))))
    bottom = min(height, int(np.ceil(max(y0, y1))))
    if left >= right or top >= bottom:
        return
    target = np.array(color, dtype=np.float32)
    if alpha >= 1.0:
        img[top:bottom, left:right] = target.astype(np.uint8)
    else:
        region = img[top:bottom, left:right].astype(np.float32)
        img[top:bottom, left:right] = ((1.0 - alpha) * region + alpha * target).astype(np.uint8)


def _line(
    img: np.ndarray,
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    color: tuple[int, int, int],
    width: int = 1,
) -> None:
    steps = max(abs(int(x1 - x0)), abs(int(y1 - y0)), 1)
    for x, y in zip(np.linspace(x0, x1, steps + 1), np.linspace(y0, y1, steps + 1)):
        _rect(img, x - width / 2, y - width / 2, x + width / 2, y + width / 2, color)


def _circle(
    img: np.ndarray,
    cx: float,
    cy: float,
    radius: float,
    color: tuple[int, int, int],
    alpha: float = 1.0,
    ring: float = 0.0,
) -> None:
    yy, xx = np.mgrid[0 : img.shape[0], 0 : img.shape[1]]
    dist = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    mask = dist <= radius
    if ring > 0:
        mask &= dist >= radius - ring
    target = np.array(color, dtype=np.float32)
    if alpha >= 1.0:
        img[mask] = target.astype(np.uint8)
    else:
        img[mask] = ((1.0 - alpha) * img[mask].astype(np.float32) + alpha * target).astype(np.uint8)


def _poly(
    img: np.ndarray,
    points: list[tuple[float, float]],
    color: tuple[int, int, int],
    alpha: float = 1.0,
) -> None:
    ys = [point[1] for point in points]
    y0 = int(max(0, min(ys)))
    y1 = int(min(img.shape[0], max(ys) + 1))
    for y in range(y0, y1):
        nodes: list[float] = []
        j = len(points) - 1
        for i in range(len(points)):
            xi, yi = points[i]
            xj, yj = points[j]
            if (yi < y <= yj) or (yj < y <= yi):
                nodes.append(xi + (y - yi) * (xj - xi) / (yj - yi))
            j = i
        nodes.sort()
        for k in range(0, len(nodes) - 1, 2):
            _rect(img, nodes[k], y, nodes[k + 1], y + 1, color, alpha)


def _background(img: np.ndarray, kind: str, rng: np.random.Generator) -> None:
    base = BACKGROUND_RGB[kind]
    img[:] = base
    if kind == "桌面":
        _rect(img, 0, 24, img.shape[1], img.shape[0], (190, 178, 160))
    noise = rng.normal(0.0, 3.0, img.shape)
    img[:] = np.clip(img.astype(np.float32) + noise, 0, 255).astype(np.uint8)


def _shade(color: tuple[int, int, int], factor: float = 0.62) -> tuple[int, int, int]:
    return tuple(int(value * factor) for value in color)


def _draw_bag(
    img: np.ndarray, cx: float, cy: float, scale: float, color: tuple[int, int, int]
) -> None:
    dark = _shade(color)
    _rect(img, cx - 7 * scale, cy - 4 * scale, cx + 7 * scale, cy + 7 * scale, color)
    _line(img, cx - 7 * scale, cy - 1 * scale, cx + 7 * scale, cy - 1 * scale, dark, 1)
    _rect(img, cx - 3 * scale, cy - 10 * scale, cx + 3 * scale, cy - 8 * scale, dark)
    _rect(img, cx - 3 * scale, cy - 8 * scale, cx - 2 * scale, cy - 4 * scale, dark)
    _rect(img, cx + 2 * scale, cy - 8 * scale, cx + 3 * scale, cy - 4 * scale, dark)


def _draw_shoe(
    img: np.ndarray, cx: float, cy: float, scale: float, color: tuple[int, int, int]
) -> None:
    dark = _shade(color)
    _poly(
        img,
        [
            (cx - 10 * scale, cy + 4 * scale),
            (cx - 6 * scale, cy - 5 * scale),
            (cx + 3 * scale, cy - 3 * scale),
            (cx + 9 * scale, cy + 4 * scale),
        ],
        color,
    )
    _rect(img, cx - 10 * scale, cy + 4 * scale, cx + 10 * scale, cy + 7 * scale, dark)
    for offset in (-2, 0, 2):
        _line(
            img,
            cx - 4 * scale,
            cy + (offset - 1) * scale,
            cx + 1 * scale,
            cy + (offset + 1) * scale,
            (235, 232, 224),
            1,
        )


def _draw_cup(
    img: np.ndarray, cx: float, cy: float, scale: float, color: tuple[int, int, int]
) -> None:
    dark = _shade(color)
    _poly(
        img,
        [
            (cx - 5 * scale, cy - 6 * scale),
            (cx + 5 * scale, cy - 6 * scale),
            (cx + 3.5 * scale, cy + 7 * scale),
            (cx - 3.5 * scale, cy + 7 * scale),
        ],
        color,
    )
    _line(img, cx - 5 * scale, cy - 6 * scale, cx + 5 * scale, cy - 6 * scale, dark, 1)
    _circle(img, cx + 6 * scale, cy, 3.5 * scale, dark, ring=1.5 * scale)


def _draw_book(
    img: np.ndarray, cx: float, cy: float, scale: float, color: tuple[int, int, int]
) -> None:
    dark = _shade(color)
    _rect(img, cx - 6 * scale, cy - 8 * scale, cx + 6 * scale, cy + 8 * scale, color)
    _rect(img, cx - 6 * scale, cy - 8 * scale, cx - 4 * scale, cy + 8 * scale, dark)
    for offset in (-5, -1, 3, 7):
        _line(
            img,
            cx - 2 * scale,
            cy + offset * scale,
            cx + 4 * scale,
            cy + offset * scale,
            (235, 232, 224),
            1,
        )


def _draw_object(
    img: np.ndarray,
    category: str,
    cx: float,
    cy: float,
    scale: float,
    color: tuple[int, int, int],
) -> None:
    if category == "包":
        _draw_bag(img, cx, cy, scale, color)
    elif category == "鞋":
        _draw_shoe(img, cx, cy, scale, color)
    elif category == "杯":
        _draw_cup(img, cx, cy, scale, color)
    else:
        _draw_book(img, cx, cy, scale, color)


def render_image(combo: dict[str, Any], index: int, rng: np.random.Generator) -> np.ndarray:
    """Render one 32x32 image with small position/scale jitter."""
    img = np.zeros((IMAGE_SIZE, IMAGE_SIZE, 3), dtype=np.uint8)
    _background(img, combo["background"], rng)
    scale = 0.88 + 0.18 * rng.random()
    cx = IMAGE_SIZE / 2 + rng.uniform(-1.6, 1.6)
    cy = IMAGE_SIZE / 2 + 1.0 + rng.uniform(-1.6, 1.6)
    color = COLOR_RGB[combo["color"]]
    _draw_object(img, combo["category"], cx, cy, scale, color)
    noise = rng.normal(0.0, 2.0, img.shape)
    return np.clip(img.astype(np.float32) + noise, 0, 255).astype(np.uint8)


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def make_dataset(
    out_dir: Path, per_combo: int = PER_COMBO, seed: int = SEEDS["gen"]
) -> dict[str, Any]:
    """Generate images, CSVs, and summary.json under ``out_dir``."""
    import matplotlib.image as mpimg

    out_dir = Path(out_dir)
    image_dir = out_dir / "images"
    image_dir.mkdir(parents=True, exist_ok=True)
    combos = plan_combos()
    rows = plan_images(per_combo)
    for index, row in enumerate(rows):
        combo = next(item for item in combos if item["combo_id"] == row["combo_id"])
        rng = np.random.default_rng(seed + index)
        image = render_image(combo, index, rng)
        mpimg.imsave(out_dir / row["path"], image)
    _write_csv(out_dir / "images.csv", rows)
    combo_rows = []
    for combo in combos:
        combo_rows.append(
            {
                **combo,
                "images": sum(1 for row in rows if row["combo_id"] == combo["combo_id"]),
            }
        )
    _write_csv(out_dir / "combos.csv", combo_rows)
    summary = {
        "seed": seed,
        "image_size": IMAGE_SIZE,
        "source": "synthetic",
        "license": "教学示例",
        "per_combo": per_combo,
        "combos": len(combos),
        "images": len(rows),
        "splits": {
            split: {
                "combos": sum(1 for combo in combos if combo["split"] == split),
                "images": sum(1 for row in rows if row["split"] == split),
            }
            for split in SPLITS
        },
        "categories": {
            value: sum(1 for row in rows if row["category"] == value) for value in CATEGORIES
        },
        "colors": {value: sum(1 for row in rows if row["color"] == value) for value in COLORS},
        "backgrounds": {
            value: sum(1 for row in rows if row["background"] == value) for value in BACKGROUNDS
        },
    }
    (out_dir / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return summary


def load_images(data_dir: Path) -> list[dict[str, str]]:
    with (Path(data_dir) / "images.csv").open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def load_combos(data_dir: Path) -> list[dict[str, str]]:
    with (Path(data_dir) / "combos.csv").open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def load_image(path: str | Path) -> np.ndarray:
    """Load a PNG as uint8 RGB; the chapter always uses 32x32 images."""
    import matplotlib.image as mpimg

    image = mpimg.imread(path)
    if image.dtype != np.uint8:
        image = np.clip(image * 255.0, 0, 255).astype(np.uint8)
    if image.ndim == 2:
        image = np.stack([image] * 3, axis=-1)
    if image.shape[-1] == 4:
        image = image[..., :3]
    return image


def load_split_arrays(data_dir: Path, split: str) -> dict[str, Any]:
    """Load one split as float32 images in [-1, 1] and integer condition labels."""
    data_dir = Path(data_dir)
    rows = [row for row in load_images(data_dir) if row["split"] == split]
    if not rows:
        raise ValueError(f"empty split: {split}")
    images = np.stack([load_image(data_dir / row["path"]) for row in rows])
    images = images.astype(np.float32) / 127.5 - 1.0
    labels = {
        "category": [CATEGORIES.index(row["category"]) for row in rows],
        "color": [COLORS.index(row["color"]) for row in rows],
        "background": [BACKGROUNDS.index(row["background"]) for row in rows],
    }
    pairs = list(zip(labels["category"], labels["color"], labels["background"]))
    return {"rows": rows, "images": images, "labels": labels, "pairs": pairs}
