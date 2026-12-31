"""第 10 章 Git 练习项目：价格解析、筛选与统计。"""

import csv
import re
from pathlib import Path

FIELDS = ("item_id", "title", "price", "condition", "category")


def parse_price(text):
    """从价格文本里取第一个数字；面议或找不到数字时返回 None。"""
    if text is None:
        return None
    matches = re.findall(r"-?\d+\.?\d*", text)
    if not matches:
        return None
    value = float(matches[0])
    if value < 0:
        return None
    return value


def load_rows(path):
    """读取商品表，保留 5 个字段的原始文本。"""
    rows = []
    with Path(path).open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for raw in reader:
            rows.append({field: (raw.get(field) or "").strip() for field in FIELDS})
    return rows


def filter_rows(rows, max_price):
    """保留价格可解析且不超过上限的行。"""
    picked = []
    for row in rows:
        price = parse_price(row["price"])
        if price is not None and price <= max_price:
            picked.append(row)
    return picked


def summarize(rows):
    """返回 (件数, 均价)；空列表返回 (0, 0.0)。"""
    prices = []
    for row in rows:
        price = parse_price(row["price"])
        if price is not None:
            prices.append(price)
    if not prices:
        return 0, 0.0
    return len(prices), round(sum(prices) / len(prices), 2)
