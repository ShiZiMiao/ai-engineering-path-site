"""第 23 章：把 8 行商品表构造成 8×6 教学特征矩阵。"""

from __future__ import annotations

import csv
import logging
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
PRODUCTS_CSV = ROOT / "products.csv"

CATEGORIES = ["数码", "图书", "生活用品", "家具"]
CONDITION_SCORE = {"八成新": 0.0, "九成新": 1.0, "全新": 2.0}
FEATURE_NAMES = [
    "price_scaled",
    "condition_scaled",
    "cat_数码",
    "cat_图书",
    "cat_生活用品",
    "cat_家具",
]

logger = logging.getLogger(__name__)


def load_products(path: Path = PRODUCTS_CSV) -> list[dict[str, str]]:
    """读 8 行商品表；字段仍是第 4 章/第 22 章的 5 个字段。"""
    with path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    if len(rows) != 8:
        raise ValueError(f"expected 8 products, got {len(rows)}")
    return rows


def parse_price(text: str) -> float | None:
    """把 '300元' 转成 300.0；'面议' 返回 None。"""
    text = text.strip()
    if text == "面议":
        return None
    if not text.endswith("元"):
        raise ValueError(f"unexpected price: {text!r}")
    return float(text.removesuffix("元"))


def _prepare_prices(
    rows: list[dict[str, str]],
) -> tuple[list[float], list[bool], float]:
    prices = [parse_price(row["price"]) for row in rows]
    known = [price for price in prices if price is not None]
    median = float(np.median(known))
    filled = [median if price is None else price for price in prices]
    imputed = [price is None for price in prices]
    if any(imputed):
        logger.warning(
            "imputed %d missing price(s) with median %.1f",
            sum(imputed),
            median,
        )
    return filled, imputed, median


def _one_hot(category: str) -> list[float]:
    return [1.0 if category == name else 0.0 for name in CATEGORIES]


def build_raw_feature_matrix(rows: list[dict[str, str]]) -> np.ndarray:
    """原始尺度：价格用元、成色用 0/1/2、品类 one-hot。"""
    filled, _, _ = _prepare_prices(rows)
    matrix = []
    for row, price in zip(rows, filled):
        matrix.append([price, CONDITION_SCORE[row["condition"]], *_one_hot(row["category"])])
    return np.asarray(matrix, dtype=np.float64)


def build_feature_matrix(
    rows: list[dict[str, str]],
) -> tuple[np.ndarray, list[str], list[bool]]:
    """缩放后：价格 min-max 到 0–1、成色除以 2、品类 one-hot。"""
    filled, imputed, _ = _prepare_prices(rows)
    price_min = min(filled)
    price_max = max(filled)
    if price_max == price_min:
        raise ValueError("price column is constant; min-max is undefined")

    matrix = []
    for row, price in zip(rows, filled):
        price_scaled = (price - price_min) / (price_max - price_min)
        condition_scaled = CONDITION_SCORE[row["condition"]] / 2.0
        matrix.append([price_scaled, condition_scaled, *_one_hot(row["category"])])

    features = np.asarray(matrix, dtype=np.float64)
    if features.shape != (len(rows), len(FEATURE_NAMES)):
        raise ValueError(f"unexpected feature shape: {features.shape}")
    item_ids = [row["item_id"] for row in rows]
    return features, item_ids, imputed
