"""第 15 章：价格解析、筛选与统计（沿用第 14 章行为）。"""

import csv
import re
from pathlib import Path

FIELDS = ("item_id", "title", "price", "condition", "category")
Row = dict[str, str]


def parse_price(text: str | None) -> float | None:
    """从价格文本里取第一个数字；面议、负数或找不到数字时返回 None。"""
    if text is None:
        return None
    cleaned = text.replace(",", "")
    matches = re.findall(r"-?\d+\.?\d*", cleaned)
    if not matches:
        return None
    value = float(matches[0])
    if value < 0:
        return None
    return value


def load_rows(path: Path) -> list[Row]:
    """读取商品表，保留 5 个字段的原始文本。"""
    rows: list[Row] = []
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for raw in reader:
            rows.append({field: (raw.get(field) or "").strip() for field in FIELDS})
    return rows


def filter_rows(rows: list[Row], max_price: float) -> list[Row]:
    """保留价格可解析且不超过上限的行。"""
    picked: list[Row] = []
    for row in rows:
        price = parse_price(row["price"])
        if price is not None and price <= max_price:
            picked.append(row)
    return picked


def filter_by_category(rows: list[Row], category: str) -> list[Row]:
    """按品类精确匹配；category 为空时返回不过滤的结果。"""
    if not category:
        return rows
    return [row for row in rows if row["category"] == category]


def summarize(rows: list[Row]) -> tuple[int, float]:
    """返回 (件数, 均价)；空列表返回 (0, 0.0)。"""
    prices: list[float] = []
    for row in rows:
        price = parse_price(row["price"])
        if price is not None:
            prices.append(price)
    if not prices:
        return 0, 0.0
    return len(prices), round(sum(prices) / len(prices), 2)
