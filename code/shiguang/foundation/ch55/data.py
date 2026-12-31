"""Synthetic image-text data for chapter 19.

The module draws small 64x64 RGB images with NumPy, writes image-text pairs and
an OCR subset, and returns rows that the training/evaluation code consumes.
No external images, models, or network access are used.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

import numpy as np

COLORS = {
    "红色": (205, 70, 70),
    "蓝色": (70, 105, 200),
    "灰色": (125, 125, 130),
}
FONT_5X7 = {
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00010", "00100", "01000", "11111"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00001", "01110"],
}


def _rgb(color: str, condition: str) -> tuple[int, int, int]:
    base = COLORS[color]
    factor = 0.82 if condition == "八成新" else 1.0
    return tuple(int(v * factor) for v in base)


def _shade(color: tuple[int, int, int], factor: float) -> tuple[int, int, int]:
    return tuple(int(max(0, min(255, v * factor))) for v in color)


def _rect(img: np.ndarray, x0: int, y0: int, x1: int, y1: int, color: tuple[int, int, int]) -> None:
    h, w = img.shape[:2]
    x0, x1 = max(0, x0), min(w, x1)
    y0, y1 = max(0, y0), min(h, y1)
    if x0 < x1 and y0 < y1:
        img[y0:y1, x0:x1] = color


def _line(
    img: np.ndarray, x0: int, y0: int, x1: int, y1: int, color: tuple[int, int, int], width: int = 1
) -> None:
    steps = max(abs(x1 - x0), abs(y1 - y0), 1)
    xs = np.linspace(x0, x1, steps + 1).astype(int)
    ys = np.linspace(y0, y1, steps + 1).astype(int)
    for x, y in zip(xs, ys):
        _rect(img, x, y, x + width, y + width, color)


def _draw_keyboard(
    img: np.ndarray, color: tuple[int, int, int], rng: np.random.Generator, size: int
) -> None:
    w = int(size * rng.uniform(0.58, 0.70))
    h = int(size * rng.uniform(0.34, 0.42))
    x0 = (size - w) // 2 + int(rng.integers(-3, 4))
    y0 = (size - h) // 2 + int(rng.integers(-4, 5))
    _rect(img, x0 - 2, y0 - 2, x0 + w + 2, y0 + h + 2, (45, 45, 50))
    _rect(img, x0, y0, x0 + w, y0 + h, color)
    key = _shade(color, 0.78)
    for row in range(3):
        for col in range(5):
            kx = x0 + 4 + col * (w - 8) // 5
            ky = y0 + 4 + row * (h - 8) // 3
            _rect(img, kx, ky, kx + (w - 10) // 5, ky + (h - 10) // 3, key)


def _draw_headphones(
    img: np.ndarray, color: tuple[int, int, int], rng: np.random.Generator, size: int
) -> None:
    cx = size // 2 + int(rng.integers(-3, 4))
    cy = size // 2 + int(rng.integers(-2, 5))
    radius = int(size * rng.uniform(0.22, 0.28))
    yy, xx = np.ogrid[:size, :size]
    dist = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    band = np.abs(dist - radius) < 4
    img[band] = color
    cup = _shade(color, 0.75)
    _rect(img, cx - radius - 9, cy + radius - 10, cx - radius + 3, cy + radius + 8, cup)
    _rect(img, cx + radius - 3, cy + radius - 10, cx + radius + 9, cy + radius + 8, cup)


def _draw_pot(
    img: np.ndarray, color: tuple[int, int, int], rng: np.random.Generator, size: int
) -> None:
    cx = size // 2 + int(rng.integers(-3, 4))
    cy = size // 2 + int(rng.integers(-2, 5))
    radius = int(size * rng.uniform(0.20, 0.26))
    yy, xx = np.ogrid[:size, :size]
    body = (xx - cx) ** 2 + (yy - cy) ** 2 <= radius**2
    img[body] = color
    lid = _shade(color, 0.72)
    _rect(img, cx - radius, cy - radius + 4, cx + radius, cy - radius + 7, lid)
    _rect(img, cx + radius, cy - 3, cx + radius + 13, cy + 5, _shade(color, 0.62))


def _draw_book(
    img: np.ndarray, color: tuple[int, int, int], rng: np.random.Generator, size: int
) -> None:
    w = int(size * rng.uniform(0.34, 0.44))
    h = int(size * rng.uniform(0.44, 0.54))
    x0 = (size - w) // 2 + int(rng.integers(-4, 5))
    y0 = (size - h) // 2 + int(rng.integers(-4, 5))
    _rect(img, x0, y0, x0 + w, y0 + h, color)
    _rect(img, x0, y0, x0 + 4, y0 + h, _shade(color, 0.55))
    for row in range(3):
        y = y0 + 8 + row * (h - 14) // 3
        _rect(img, x0 + 8, y, x0 + w - 6, y + 2, (245, 245, 240))


def _add_scratches(img: np.ndarray, rng: np.random.Generator, count: int = 5) -> None:
    size = img.shape[0]
    for _ in range(count):
        x0 = int(rng.integers(6, size - 12))
        y0 = int(rng.integers(6, size - 12))
        dx = int(rng.integers(4, 14))
        dy = int(rng.integers(-5, 6))
        _line(img, x0, y0, x0 + dx, y0 + dy, (70, 70, 72), 1)


def draw_image(
    category: str, color: str, condition: str, rng: np.random.Generator, size: int = 64
) -> np.ndarray:
    """Draw one synthetic product image."""
    img = np.full((size, size, 3), 236.0, dtype=np.float32)
    img += rng.normal(0, 4.0, (size, size, 1))
    img = np.clip(img, 0, 255).astype(np.uint8)
    rgb = _rgb(color, condition)
    if category == "键盘":
        _draw_keyboard(img, rgb, rng, size)
    elif category == "耳机":
        _draw_headphones(img, rgb, rng, size)
    elif category == "锅具":
        _draw_pot(img, rgb, rng, size)
    else:
        _draw_book(img, rgb, rng, size)
    if condition == "八成新":
        _add_scratches(img, rng)
    return img


def combo_list(config: dict[str, Any]) -> list[tuple[str, str, str]]:
    return [
        (c, col, cond)
        for c in config["categories"]
        for col in config["colors"]
        for cond in config["conditions"]
    ]


def combo_id_map(config: dict[str, Any]) -> dict[tuple[str, str, str], str]:
    return {combo: f"C{i:02d}" for i, combo in enumerate(combo_list(config), start=1)}


def split_for_combo(combo: tuple[str, str, str], config: dict[str, Any]) -> str:
    if combo in {tuple(x) for x in config["val_combos"]}:
        return "val"
    if combo in {tuple(x) for x in config["test_combos"]}:
        return "test"
    return "train"


def _count_for_combo(combo: tuple[str, str, str], config: dict[str, Any], confound: bool) -> int:
    count = int(config["images_per_combo"])
    if not confound or split_for_combo(combo, config) != "train":
        return count
    category, color, _ = combo
    if color != "红色":
        return count
    return count * 3 if category == "键盘" else 0


def build_rows(config: dict[str, Any], confound: bool = False) -> list[dict[str, Any]]:
    """Build 480 image-text rows; confound keeps 18/3/3 combos and 360 train.

    Confound is a 3x oversample of the existing 20 red-keyboard images per
    combo (same pixels, repeated rows), plus removal of red non-keyboard train
    images. It does not generate new red-keyboard images.
    """
    rows: list[dict[str, Any]] = []
    ids = combo_id_map(config)
    base_seed = int(config["gen_seed"])
    images_per_combo = int(config["images_per_combo"])
    template = config["templates"][0]
    image_no = 1
    for combo_index, combo in enumerate(combo_list(config)):
        category, color, condition = combo
        split = split_for_combo(combo, config)
        count = _count_for_combo(combo, config, confound)
        indices = list(range(count))
        if confound and count > images_per_combo:
            np.random.default_rng(int(config["confound_seed"]) + combo_index).shuffle(indices)
        for i in indices:
            source_i = i % images_per_combo
            rng = np.random.default_rng(base_seed + combo_index * 1000 + source_i)
            image = draw_image(category, color, condition, rng, int(config["image_size"]))
            rows.append(
                {
                    "image_id": f"IM{image_no:04d}",
                    "combo_id": ids[combo],
                    "category": category,
                    "color": color,
                    "condition": condition,
                    "caption": template.format(category=category, color=color, condition=condition),
                    "split": split,
                    "image": image,
                }
            )
            image_no += 1
    return rows


def save_rows(rows: list[dict[str, Any]], data_dir: Path) -> None:
    """Write PNG images and pairs.csv; the CSV never contains pixels."""
    import matplotlib.image as mpimg

    image_dir = data_dir / "images"
    image_dir.mkdir(parents=True, exist_ok=True)
    fields = ["image_id", "combo_id", "category", "color", "condition", "caption", "split"]
    with (data_dir / "pairs.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            path = image_dir / f"{row['image_id']}.png"
            mpimg.imsave(path, row["image"])
            writer.writerow({k: row[k] for k in fields})


def load_rows(data_dir: Path, split: str | None = None) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with (data_dir / "pairs.csv").open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            if split is None or row["split"] == split:
                row["path"] = str(data_dir / "images" / f"{row['image_id']}.png")
                rows.append(row)
    return rows


def load_image(path: str | Path, size: int = 64) -> np.ndarray:
    import matplotlib.image as mpimg

    img = mpimg.imread(str(path))
    if img.ndim == 3 and img.shape[2] == 4:
        img = img[:, :, :3]
    if img.dtype != np.uint8:
        img = np.clip(img * 255.0, 0, 255).astype(np.uint8)
    if img.shape[0] != size or img.shape[1] != size:
        raise ValueError(f"expected {size}x{size}, got {img.shape}")
    return img


def _draw_glyph(img: np.ndarray, char: str, x: int, y: int, scale: int) -> None:
    for row, line in enumerate(FONT_5X7[char]):
        for col, bit in enumerate(line):
            if bit == "1":
                _rect(
                    img,
                    x + col * scale,
                    y + row * scale,
                    x + (col + 1) * scale,
                    y + (row + 1) * scale,
                    (20, 20, 25),
                )


def rotate_image(img: np.ndarray, angle: float) -> np.ndarray:
    if angle == 0:
        return img.copy()
    h, w = img.shape[:2]
    cx, cy = (w - 1) / 2.0, (h - 1) / 2.0
    theta = np.deg2rad(angle)
    cos_t, sin_t = np.cos(theta), np.sin(theta)
    ys, xs = np.indices((h, w), dtype=np.float32)
    x = xs - cx
    y = ys - cy
    xin = cos_t * x + sin_t * y + cx
    yin = -sin_t * x + cos_t * y + cy
    valid = (xin >= 0) & (xin <= w - 1) & (yin >= 0) & (yin <= h - 1)
    out = np.full_like(img, 236)
    xi = np.clip(np.rint(xin).astype(int), 0, w - 1)
    yi = np.clip(np.rint(yin).astype(int), 0, h - 1)
    out[valid] = img[yi[valid], xi[valid]]
    return out


def box_blur(img: np.ndarray, radius: int) -> np.ndarray:
    if radius <= 0:
        return img
    pad = radius
    padded = np.pad(img.astype(np.float32), ((pad, pad), (pad, pad), (0, 0)), mode="edge")
    acc = np.zeros_like(img, dtype=np.float32)
    count = 0
    for dy in range(-radius, radius + 1):
        for dx in range(-radius, radius + 1):
            acc += padded[pad + dy : pad + dy + img.shape[0], pad + dx : pad + dx + img.shape[1]]
            count += 1
    return np.clip(acc / count, 0, 255).astype(np.uint8)


def adjust_contrast(img: np.ndarray, factor: float) -> np.ndarray:
    out = (img.astype(np.float32) - 128.0) * factor + 128.0
    return np.clip(out, 0, 255).astype(np.uint8)


def render_ocr_image(
    text: str, rotation: int, blur: int, contrast: float, rng: np.random.Generator, size: int = 64
) -> np.ndarray:
    img = np.full((size, size, 3), 232.0, dtype=np.float32)
    img += rng.normal(0, 3.0, (size, size, 1))
    img = np.clip(img, 0, 255).astype(np.uint8)
    _rect(img, 10, 40, size - 10, size - 4, (90, 120, 170))
    _rect(img, 10, 40, size - 10, 43, (55, 75, 110))
    _rect(img, 3, 3, size - 3, 32, (252, 252, 248))
    _rect(img, 3, 3, size - 3, 4, (180, 180, 175))
    x = 6
    for char in text:
        _draw_glyph(img, char, x, 8, 3)
        x += 18
    img = rotate_image(img, float(rotation))
    img = box_blur(img, blur)
    img = adjust_contrast(img, contrast)
    return img


def build_ocr_rows(config: dict[str, Any], smoke: bool = False) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    ocr_no = 1
    seed = int(config["ocr_seed"])
    plans = [(5, 2, 2), (5, 3, 1), (5, 2, 2), (5, 3, 1)]
    for text_index, text in enumerate(config["ocr_texts"]):
        rng = np.random.default_rng(seed + text_index)
        for r_index, rotation in enumerate(config["ocr_rotations"]):
            block = [(rotation, b, c) for b in config["ocr_blurs"] for c in config["ocr_contrasts"]]
            rng.shuffle(block)
            start = 0
            for split, count in zip(("train", "val", "test"), plans[r_index % len(plans)]):
                for blur, contrast in [(item[1], item[2]) for item in block[start : start + count]]:
                    image_rng = np.random.default_rng(
                        seed + text_index * 100 + r_index * 10 + start
                    )
                    image = render_ocr_image(
                        text, rotation, blur, contrast, image_rng, int(config["image_size"])
                    )
                    rows.append(
                        {
                            "ocr_id": f"OC{ocr_no:04d}",
                            "text": text,
                            "rotation_deg": rotation,
                            "blur": blur,
                            "contrast": contrast,
                            "split": split,
                            "image": image,
                        }
                    )
                    ocr_no += 1
                start += count
    for text_index, text in enumerate(config["ocr_texts"]):
        train = [row for row in rows if row["split"] == "train" and row["text"] == text]
        clean = [
            row
            for row in train
            if row["rotation_deg"] == 0 and row["blur"] == 0 and float(row["contrast"]) >= 0.99
        ]
        need = 3 - len(clean)
        if need <= 0:
            continue
        clean_ids = {id(row) for row in clean}
        remove_list = [id(row) for row in train if id(row) not in clean_ids][:need]
        remove = set(remove_list)
        rows = [row for row in rows if id(row) not in remove]
        for j in range(need):
            image_rng = np.random.default_rng(seed + text_index * 100 + 900 + j)
            image = render_ocr_image(text, 0, 0, 1.0, image_rng, int(config["image_size"]))
            rows.append(
                {
                    "ocr_id": f"OC{ocr_no:04d}",
                    "text": text,
                    "rotation_deg": 0,
                    "blur": 0,
                    "contrast": 1.0,
                    "split": "train",
                    "image": image,
                }
            )
            ocr_no += 1
    if smoke:
        train = [row for row in rows if row["split"] == "train"][:12]
        val = [row for row in rows if row["split"] == "val"][:6]
        test = [row for row in rows if row["split"] == "test"][:6]
        if not test:
            raise ValueError("smoke OCR split has no test rows")
        rows = train + val + test
    return rows


def save_ocr_rows(rows: list[dict[str, Any]], data_dir: Path) -> None:
    import matplotlib.image as mpimg

    image_dir = data_dir / "ocr"
    image_dir.mkdir(parents=True, exist_ok=True)
    fields = ["ocr_id", "text", "rotation_deg", "blur", "contrast", "split"]
    with (data_dir / "ocr.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            path = image_dir / f"{row['ocr_id']}.png"
            mpimg.imsave(path, row["image"])
            writer.writerow({k: row[k] for k in fields})


def load_ocr_rows(data_dir: Path, split: str | None = None) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with (data_dir / "ocr.csv").open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            if split is None or row["split"] == split:
                row["path"] = str(data_dir / "ocr" / f"{row['ocr_id']}.png")
                rows.append(row)
    return rows


def summarize(
    rows: list[dict[str, Any]], ocr_rows: list[dict[str, Any]], config: dict[str, Any]
) -> dict[str, Any]:
    def count(key: str) -> dict[str, int]:
        out: dict[str, int] = {}
        for row in rows:
            out[row[key]] = out.get(row[key], 0) + 1
        return out

    return {
        "source": "synthetic",
        "seed_gen": config["gen_seed"],
        "seed_split": config["split_seed"],
        "seed_ocr": config["ocr_seed"],
        "seed_confound": config["confound_seed"],
        "train_seeds": config["seeds"],
        "images": len(rows),
        "combos": len({row["combo_id"] for row in rows}),
        "splits": count("split"),
        "categories": count("category"),
        "colors": count("color"),
        "conditions": count("condition"),
        "ocr_images": len(ocr_rows),
        "ocr_splits": {
            s: sum(1 for r in ocr_rows if r["split"] == s) for s in ("train", "val", "test")
        },
    }


def write_summary(summary: dict[str, Any], results_dir: Path) -> None:
    results_dir.mkdir(parents=True, exist_ok=True)
    (results_dir / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
