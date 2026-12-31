"""Synthetic P3 image set for chapter 20.

The module draws 300 small product-like images from 120 items (2-3 views each),
assigns item-level splits, and adds a constructed seller-filled baseline. No
external images, models, or network access are used.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

import numpy as np

from config import (
    CATEGORIES,
    COLOR_RGB,
    COLORS,
    CONDITIONS,
    IMAGE_SIZE,
    N_ITEMS,
    N_PER_CATEGORY,
    SEEDS,
    SELLER_RATES,
    SPLITS,
    TEXTS,
)

BACKGROUNDS = ["desk", "white", "fabric"]
LIGHTING = ["neutral", "warm", "cool"]
FONT_5X7 = {
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "2": ["01110", "10001", "00001", "00010", "00100", "01000", "11111"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
}


def plan_items() -> list[dict[str, Any]]:
    """Return the 120-item plan with exact split/view/text counts.

    The split is a deterministic stratified construction; there is no split
    random seed. Changing the split requires changing the explicit quotas below.
    """
    items: list[dict[str, Any]] = []
    index = 0
    per_split = {"train": 18, "val": 6, "test": 6}
    view_counts = {"train": (9, 9), "val": (3, 3), "test": (3, 3)}
    text_counts = {"train": (3, 3), "val": (1, 1), "test": (1, 1)}
    for category in CATEGORIES:
        assert N_PER_CATEGORY == 30
        for split in SPLITS:
            n3, n2 = view_counts[split]
            total = n3 + n2
            assert total == per_split[split]
            color_pool = (COLORS * ((total // len(COLORS)) + 1))[:total]
            cond_pool = [CONDITIONS[(i + (0 if split == "train" else 1)) % 2] for i in range(total)]
            text3, text2 = text_counts[split]
            for j in range(total):
                n_views = 3 if j < n3 else 2
                has_text = (j < text3) or (n3 <= j < n3 + text2)
                text = TEXTS[index % len(TEXTS)] if has_text else ""
                items.append(
                    {
                        "item_id": f"IT{index + 1:04d}",
                        "category": category,
                        "color": color_pool[j],
                        "condition": cond_pool[j],
                        "text": text,
                        "n_views": n_views,
                        "split": split,
                    }
                )
                index += 1
    assert len(items) == N_ITEMS
    return items


def _rect(
    img: np.ndarray,
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    color: tuple[int, int, int],
    alpha: float = 1.0,
) -> None:
    h, w = img.shape[:2]
    xa, xb = sorted((int(round(x0)), int(round(x1))))
    ya, yb = sorted((int(round(y0)), int(round(y1))))
    xa, xb = max(0, xa), min(w, xb)
    ya, yb = max(0, ya), min(h, yb)
    if xa >= xb or ya >= yb:
        return
    target = np.array(color, dtype=np.float32)
    if alpha >= 1.0:
        img[ya:yb, xa:xb] = target.astype(np.uint8)
    else:
        img[ya:yb, xa:xb] = (
            (1.0 - alpha) * img[ya:yb, xa:xb].astype(np.float32) + alpha * target
        ).astype(np.uint8)


def _line(
    img: np.ndarray,
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    color: tuple[int, int, int],
    width: int = 2,
    alpha: float = 1.0,
) -> None:
    steps = max(abs(int(x1 - x0)), abs(int(y1 - y0)), 1)
    xs = np.linspace(x0, x1, steps + 1)
    ys = np.linspace(y0, y1, steps + 1)
    for x, y in zip(xs, ys):
        _rect(img, x, y, x + width, y + width, color, alpha)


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
    ys = [p[1] for p in points]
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


def _shear(x: float, y: float, cx: float, cy: float, k: float) -> tuple[float, float]:
    return x + k * (y - cy), y


def _square(
    cx: float,
    cy: float,
    half_w: float,
    half_h: float,
    k: float,
) -> list[tuple[float, float]]:
    pts = [
        (cx - half_w, cy - half_h),
        (cx + half_w, cy - half_h),
        (cx + half_w, cy + half_h),
        (cx - half_w, cy + half_h),
    ]
    return [_shear(x, y, cx, cy, k) for x, y in pts]


def _background(img: np.ndarray, kind: str, rng: np.random.Generator) -> None:
    base = {
        "desk": (212, 201, 184),
        "white": (244, 244, 242),
        "fabric": (205, 214, 222),
    }[kind]
    img[:] = base
    noise = rng.normal(0.0, 3.0, img.shape)
    img[:] = np.clip(img.astype(np.float32) + noise, 0, 255).astype(np.uint8)


def _draw_keyboard(
    img: np.ndarray, cx: float, cy: float, scale: float, k: float, color: tuple[int, int, int]
) -> None:
    body = _square(cx, cy, 31 * scale, 13 * scale, k)
    _poly(img, body, tuple(int(v * 0.55) for v in color))
    for row in range(4):
        for col in range(11):
            x = cx - 26 * scale + col * 4.8 * scale
            y = cy - 9 * scale + row * 4.4 * scale
            key = _square(x, y, 1.8 * scale, 1.5 * scale, k)
            _poly(img, key, color)
    space = _square(cx, cy + 9.0 * scale, 13 * scale, 1.5 * scale, k)
    _poly(img, space, color)


def _draw_earphone(
    img: np.ndarray, cx: float, cy: float, scale: float, k: float, color: tuple[int, int, int]
) -> None:
    band = tuple(int(v * 0.7) for v in color)
    for t in np.linspace(0.0, 1.0, 21):
        angle = np.pi * (0.15 + 0.7 * t)
        x = cx + 24 * scale * np.cos(angle)
        y = cy - 20 * scale * np.sin(angle)
        xs, ys = _shear(x, y, cx, cy, k)
        _rect(img, xs - 2, ys - 2, xs + 2, ys + 2, band)
    for sign in (-1, 1):
        x = cx + sign * 24 * scale
        y = cy + 2 * scale
        xs, ys = _shear(x, y, cx, cy, k)
        _circle(img, xs, ys, 8 * scale, color)
        _circle(img, xs, ys, 5 * scale, tuple(int(v * 0.55) for v in color))


def _draw_pot(
    img: np.ndarray, cx: float, cy: float, scale: float, k: float, color: tuple[int, int, int]
) -> None:
    body = [
        (cx - 24 * scale, cy - 10 * scale),
        (cx + 24 * scale, cy - 10 * scale),
        (cx + 20 * scale, cy + 18 * scale),
        (cx - 20 * scale, cy + 18 * scale),
    ]
    _poly(img, [_shear(x, y, cx, cy, k) for x, y in body], color)
    lid = _square(cx, cy - 12 * scale, 26 * scale, 4 * scale, k)
    _poly(img, lid, tuple(int(v * 0.6) for v in color))
    for sign in (-1, 1):
        x = cx + sign * 28 * scale
        y = cy + 2 * scale
        xs, ys = _shear(x, y, cx, cy, k)
        _rect(img, xs - 4 * scale, ys - 2 * scale, xs + 4 * scale, ys + 2 * scale, color)


def _draw_book(
    img: np.ndarray, cx: float, cy: float, scale: float, k: float, color: tuple[int, int, int]
) -> None:
    cover = _square(cx, cy, 22 * scale, 28 * scale, k)
    _poly(img, cover, color)
    spine = [
        (cx - 22 * scale, cy - 28 * scale),
        (cx - 17 * scale, cy - 28 * scale),
        (cx - 17 * scale, cy + 28 * scale),
        (cx - 22 * scale, cy + 28 * scale),
    ]
    _poly(img, [_shear(x, y, cx, cy, k) for x, y in spine], tuple(int(v * 0.6) for v in color))
    for offset in (-12, -4, 4, 12):
        x = cx - 14 * scale
        y = cy + offset * scale
        x2 = cx + 17 * scale
        y2 = y
        _line(img, *_shear(x, y, cx, cy, k), *_shear(x2, y2, cx, cy, k), (235, 232, 224), 1)


def _draw_object(
    img: np.ndarray,
    category: str,
    cx: float,
    cy: float,
    scale: float,
    k: float,
    color: tuple[int, int, int],
) -> None:
    if category == "键盘":
        _draw_keyboard(img, cx, cy, scale, k, color)
    elif category == "耳机":
        _draw_earphone(img, cx, cy, scale, k, color)
    elif category == "锅具":
        _draw_pot(img, cx, cy, scale, k, color)
    else:
        _draw_book(img, cx, cy, scale, k, color)


def _draw_text_plate(img: np.ndarray, text: str, scale: int = 2) -> None:
    _rect(img, 56, 72, 94, 92, (248, 246, 238))
    _rect(img, 56, 72, 94, 74, (120, 120, 120))
    x = 59
    y = 76
    color = (28, 28, 32)
    for char in text:
        pattern = FONT_5X7[char]
        for row, bits in enumerate(pattern):
            for col, bit in enumerate(bits):
                if bit == "1":
                    _rect(
                        img,
                        x + col * scale,
                        y + row * scale,
                        x + (col + 1) * scale,
                        y + (row + 1) * scale,
                        color,
                    )
        x += 6 * scale


def _box_blur(img: np.ndarray, kernel: int) -> np.ndarray:
    if kernel <= 1:
        return img
    pad = kernel // 2
    padded = np.pad(img.astype(np.float32), ((pad, pad), (pad, pad), (0, 0)), mode="edge")
    h, w = img.shape[:2]
    acc = np.zeros_like(img, dtype=np.float32)
    for dy in range(kernel):
        for dx in range(kernel):
            acc += padded[dy : dy + h, dx : dx + w]
    return np.clip(acc / (kernel * kernel), 0, 255).astype(np.uint8)


def _apply_lighting(img: np.ndarray, kind: str) -> np.ndarray:
    factors = {
        "neutral": (1.0, 1.0, 1.0),
        "warm": (1.08, 1.01, 0.92),
        "cool": (0.92, 1.0, 1.08),
    }[kind]
    out = img.astype(np.float32) * np.array(factors, dtype=np.float32)
    return np.clip(out, 0, 255).astype(np.uint8)


def _add_noise(img: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    noise = rng.normal(0.0, 3.5, img.shape)
    return np.clip(img.astype(np.float32) + noise, 0, 255).astype(np.uint8)


def render_item(
    item: dict[str, Any], index: int, rng: np.random.Generator
) -> tuple[list[np.ndarray], list[int]]:
    """Render 2-3 views of one item; return images and per-view occlusion flags."""
    images: list[np.ndarray] = []
    occlusions: list[int] = []
    condition = item["condition"]
    color = COLOR_RGB[item["color"]]
    if condition == "八成新":
        color = tuple(int(v * 0.84) for v in color)
    occluded_item = int(rng.random() < 0.2)
    for view in range(item["n_views"]):
        img = np.zeros((IMAGE_SIZE, IMAGE_SIZE, 3), dtype=np.uint8)
        background = BACKGROUNDS[(index + view) % len(BACKGROUNDS)]
        lighting = LIGHTING[(index + view) % len(LIGHTING)]
        _background(img, background, rng)
        shear = 0.0 if view == 0 else (0.16 if view == 1 else -0.13)
        scale = 0.95 + 0.05 * ((index + view) % 3)
        cx, cy = 48.0, 44.0
        _draw_object(img, item["category"], cx, cy, scale, shear, color)
        if condition == "八成新":
            for _ in range(6):
                x0 = rng.uniform(20, 70)
                y0 = rng.uniform(28, 62)
                _line(
                    img,
                    x0,
                    y0,
                    x0 + rng.uniform(4, 10),
                    y0 + rng.uniform(-2, 2),
                    (70, 60, 55),
                    1,
                )
        occluded = occluded_item
        if occluded:
            _rect(img, 62, 12, 92, 42, (118, 104, 90), alpha=0.72)
        if item["text"]:
            _draw_text_plate(img, item["text"])
        img = _box_blur(img, 1 + 2 * (view % 3))
        img = _apply_lighting(img, lighting)
        img = _add_noise(img, rng)
        images.append(img)
        occlusions.append(occluded)
    return images, occlusions


def _corrupt_text(text: str, rng: np.random.Generator) -> str:
    if not text:
        return ""
    chars = list(text)
    index = int(rng.integers(0, len(chars)))
    choices = [c for c in FONT_5X7 if c != chars[index]]
    chars[index] = str(rng.choice(choices))
    return "".join(chars)


def _seller_fields(item: dict[str, Any], rng: np.random.Generator) -> dict[str, str]:
    def pick(truth: str, values: list[str], rates: dict[str, float]) -> str:
        r = rng.random()
        if r < rates["correct"]:
            return truth
        if r < rates["correct"] + rates["wrong"]:
            choices = [v for v in values if v != truth]
            return str(rng.choice(choices))
        return ""

    seller = {
        "seller_category": pick(item["category"], CATEGORIES, SELLER_RATES["category"]),
        "seller_color": pick(item["color"], COLORS, SELLER_RATES["color"]),
        "seller_condition": pick(item["condition"], CONDITIONS, SELLER_RATES["condition"]),
        "seller_text": "",
    }
    if item["text"]:
        r = rng.random()
        if r < SELLER_RATES["text_present"]["correct"]:
            seller["seller_text"] = item["text"]
        elif r < SELLER_RATES["text_present"]["correct"] + SELLER_RATES["text_present"]["wrong"]:
            seller["seller_text"] = _corrupt_text(item["text"], rng)
    else:
        if rng.random() > SELLER_RATES["text_absent"]["empty"]:
            seller["seller_text"] = str(rng.choice(TEXTS))
    return seller


def make_dataset(
    out_dir: Path, seed: int = SEEDS["gen"], item_limit: int | None = None
) -> dict[str, Any]:
    """Generate images, CSVs, and summary.json under ``out_dir``.

    ``item_limit`` is only for smoke tests; the main path uses all 120 items.
    """
    import matplotlib.image as mpimg

    out_dir = Path(out_dir)
    image_dir = out_dir / "images"
    image_dir.mkdir(parents=True, exist_ok=True)
    items = plan_items()
    if item_limit is not None:
        items = items[:item_limit]
    item_rows: list[dict[str, Any]] = []
    image_rows: list[dict[str, Any]] = []
    image_index = 0
    for index, item in enumerate(items):
        rng = np.random.default_rng(seed + index)
        seller = _seller_fields(item, rng)
        item_row = {**item, **seller}
        item_rows.append(item_row)
        views, occlusions = render_item(item, index, rng)
        for view, image in enumerate(views):
            image_index += 1
            image_id = f"IM{image_index:04d}"
            path = image_dir / f"{image_id}.png"
            mpimg.imsave(path, image)
            image_rows.append(
                {
                    "image_id": image_id,
                    "item_id": item["item_id"],
                    "view": view,
                    "lighting": LIGHTING[(index + view) % len(LIGHTING)],
                    "blur": view % 3,
                    "occlusion": occlusions[view],
                    "split": item["split"],
                    "path": str(path.relative_to(out_dir)),
                }
            )
    _write_csv(out_dir / "items.csv", item_rows)
    _write_csv(out_dir / "images.csv", image_rows)
    summary = {
        "seed": seed,
        "image_size": IMAGE_SIZE,
        "items": len(item_rows),
        "images": len(image_rows),
        "text_items": sum(1 for row in item_rows if row["text"]),
        "text_images": sum(1 for row in image_rows if _item_text(items, row["item_id"])),
        "splits": {
            split: {
                "items": sum(1 for row in item_rows if row["split"] == split),
                "images": sum(1 for row in image_rows if row["split"] == split),
                "text_items": sum(1 for row in item_rows if row["split"] == split and row["text"]),
            }
            for split in SPLITS
        },
        "categories": {c: sum(1 for row in item_rows if row["category"] == c) for c in CATEGORIES},
        "colors": {c: sum(1 for row in item_rows if row["color"] == c) for c in COLORS},
        "conditions": {c: sum(1 for row in item_rows if row["condition"] == c) for c in CONDITIONS},
    }
    (out_dir / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return summary


def _item_text(items: list[dict[str, Any]], item_id: str) -> str:
    for item in items:
        if item["item_id"] == item_id:
            return str(item["text"])
    return ""


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def load_items(data_dir: Path) -> list[dict[str, Any]]:
    with (Path(data_dir) / "items.csv").open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def load_images(data_dir: Path) -> list[dict[str, Any]]:
    with (Path(data_dir) / "images.csv").open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    for row in rows:
        row["path"] = str(Path(data_dir) / row["path"])
    return rows


def load_gold(path: Path) -> dict[str, dict[str, str]]:
    """Load adjudicated gold labels keyed by image_id.

    Evaluation must use this file, not the generator truth in items.csv.
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(
            f"{path} not found; run `python main.py annotate` before training/evaluation"
        )
    with path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    return {
        row["image_id"]: {
            "category": row["gold_category"],
            "color": row["gold_color"],
            "condition": row["gold_condition"],
            "text": row["gold_text"],
        }
        for row in rows
    }


def load_image(path: str | Path, size: int = IMAGE_SIZE) -> np.ndarray:
    import matplotlib.image as mpimg

    image = mpimg.imread(path)
    if image.dtype != np.uint8:
        image = np.clip(image * 255.0, 0, 255).astype(np.uint8)
    if image.shape[0] != size or image.shape[1] != size:
        raise ValueError(f"unexpected image shape: {image.shape}")
    return image[:, :, :3]
