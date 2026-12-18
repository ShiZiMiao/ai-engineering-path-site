"""第 16 章：价格解析、逐行读取、筛选与统计。"""

import csv
import re
from collections.abc import Iterable, Iterator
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


def iter_rows(path: Path) -> Iterator[Row]:
    """逐行读取商品表；生成器未消费完时，文件保持打开。"""
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for raw in reader:
            yield {field: (raw.get(field) or "").strip() for field in FIELDS}


def load_rows(path: Path) -> list[Row]:
    """小文件用列表版；内部复用 iter_rows，输出与第 15 章一致。"""
    return list(iter_rows(path))


def iter_filtered(rows: Iterable[Row], max_price: float) -> Iterator[Row]:
    """保留价格可解析且不超过上限的行。"""
    for row in rows:
        price = parse_price(row["price"])
        if price is not None and price <= max_price:
            yield row


def iter_by_category(rows: Iterable[Row], category: str) -> Iterator[Row]:
    """按品类精确匹配；category 为空时原样产出所有行。"""
    for row in rows:
        if not category or row["category"] == category:
            yield row


def filter_rows(rows: list[Row], max_price: float) -> list[Row]:
    """列表版包装，沿用第 15 章接口。"""
    return list(iter_filtered(rows, max_price))


def filter_by_category(rows: list[Row], category: str) -> list[Row]:
    """列表版包装，沿用第 15 章接口。"""
    return list(iter_by_category(rows, category))


def summarize(rows: Iterable[Row]) -> tuple[int, float]:
    """返回 (件数, 均价)；空输入返回 (0, 0.0)。"""
    count = 0
    total = 0.0
    for row in rows:
        price = parse_price(row["price"])
        if price is not None:
            count += 1
            total += price
    if count == 0:
        return 0, 0.0
    return count, round(total / count, 2)
