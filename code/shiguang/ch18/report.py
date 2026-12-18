"""第 18 章：从行数据到报告；不依赖具体数据源。"""

import json
from collections.abc import Iterable

from iterutils import index_by
from models import Product, RawRow, Summary
from sources import RowSource


def load_products(source: RowSource) -> list[Product]:
    """把原始行转成 Product；形状由 RawRow 保证，值域由 parse_price 处理。"""
    return [to_product(raw) for raw in source.rows()]


def to_product(raw: RawRow) -> Product:
    return Product(
        item_id=raw["item_id"],
        title=raw["title"],
        price=raw["price"],
        condition=raw["condition"],
        category=raw["category"],
    )


def summarize(products: Iterable[Product]) -> Summary:
    """统计件数、总价、均价与最高价；只统计能解析成非负数的价格。"""
    count = 0
    total = 0.0
    max_price: float | None = None
    for product in products:
        price = product.price_value()
        if price is None:
            continue
        count += 1
        total += price
        if max_price is None or price > max_price:
            max_price = price
    average = total / count if count else 0.0
    return Summary(count=count, total=total, average=average, max_price=max_price)


def print_rows(products: Iterable[Product]) -> None:
    """逐行打印；只给 --verbose 用，不参与汇总。"""
    for product in products:
        print(f"{product.item_id} {product.title} {product.price_value()}")


def summary_to_json(summary: Summary) -> str:
    return json.dumps(summary.to_dict(), ensure_ascii=False, sort_keys=True)


def index_products(products: list[Product]) -> dict[str, Product]:
    """按 item_id 建索引；演示泛型函数保留元素类型。"""
    return index_by(products, key=lambda product: product.item_id)
