"""第 19 章的数据入口：商品价格、合成价格序列、品类矩阵、合成图数组。"""

from __future__ import annotations

import csv
from pathlib import Path

import numpy as np

DATA_DIR = Path(__file__).resolve().parent
PRODUCTS_CSV = DATA_DIR / "products.csv"
FACE_TO_FACE = "面议"

CATEGORIES = ("数码", "图书", "生活用品", "家具")


def parse_price_text(text: str) -> float | None:
    """把商品表中的价格文本转成数值；面议或非法文本返回 None。"""
    cleaned = text.strip()
    if not cleaned or cleaned == FACE_TO_FACE:
        return None
    cleaned = cleaned.replace(",", "").removesuffix("元").strip()
    try:
        value = float(cleaned)
    except ValueError:
        return None
    return value if value >= 0 else None


def load_product_prices(path: Path = PRODUCTS_CSV) -> list[float]:
    """读取 8 行商品表中的 7 个可解析价格；SP007 的“面议”跳过。"""
    prices: list[float] = []
    with path.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            value = parse_price_text(row["price"])
            if value is not None:
                prices.append(value)
    return prices


def make_prices(n: int = 1_000_000, seed: int = 42) -> np.ndarray:
    """生成教学用的合成价格序列；不是平台历史数据，也不是真实规模。"""
    rng = np.random.default_rng(seed)
    prices = rng.lognormal(mean=5.0, sigma=0.6, size=n)
    return np.clip(prices, 1.0, 5000.0).round(2)


def make_category_matrix() -> np.ndarray:
    """4 个品类 × 6 个商品的教学价格矩阵；数值是构造示例。"""
    return np.array(
        [
            [300, 450, 199, 699, 899, 259],
            [25, 39, 18, 55, 12, 30],
            [80, 45, 120, 65, 99, 150],
            [120, 260, 180, 90, 320, 210],
        ],
        dtype=np.int64,
    )


def make_image_array(height: int = 240, width: int = 320) -> np.ndarray:
    """用 NumPy 画一张合成商品图：纯色背景 + 键盘块；不是真实商品图片。"""
    image = np.empty((height, width, 3), dtype=np.uint8)
    image[:, :] = np.array([205, 205, 225], dtype=np.uint8)

    image[60:200, 40:280] = np.array([45, 48, 55], dtype=np.uint8)
    for row in range(3):
        for col in range(8):
            top = 75 + row * 40
            left = 55 + col * 28
            image[top : top + 28, left : left + 22] = np.array([225, 225, 210], dtype=np.uint8)
    return image
