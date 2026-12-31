# ruff: noqa: I001, RUF100
import pytest

from cleaner import ProductCleaner
from parsing import Product, parse_price, parse_product


def test_parse_price_yuan():
    assert parse_price("300元") == 300.0


def test_parse_price_negotiable():
    assert parse_price("面议") is None


def test_parse_price_negative():
    assert parse_price("-300元") == -300.0


def test_parse_price_thousands_separator():
    assert parse_price("1,299元") == 1299.0
    assert parse_price("￥1,299.50") == 1299.5


def test_parse_product_missing_category():
    row = {
        "item_id": "SP011",
        "title": "护眼台灯",
        "price": "45元",
        "condition": "全新",
    }
    with pytest.raises(ValueError, match="category"):
        parse_product(row)


def test_cleaner_skips_bad_price():
    rows = [
        {
            "item_id": "SP010",
            "title": "坏价格商品",
            "price": "abc元",
            "condition": "八成新",
            "category": "数码",
        },
        {
            "item_id": "SP001",
            "title": "机械键盘 87键 箱说齐全",
            "price": "300元",
            "condition": "九成新",
            "category": "数码",
        },
    ]
    products, skipped = ProductCleaner(rows).clean()
    assert len(products) == 1
    assert len(skipped) == 1
    assert skipped[0]["item_id"] == "SP010"
    assert skipped[0]["row"] == 2


def test_product_rejects_negative_price():
    with pytest.raises(ValueError, match="价格为负"):
        Product("SP010", "坏价格商品", "-300元", "八成新", "数码")


def test_product_to_row_keeps_raw_price():
    product = Product("SP001", "机械键盘 87键 箱说齐全", "300元", "九成新", "数码")
    assert product.price_value() == 300.0

    product = Product("SP101", "显示器", "1,299元", "九成新", "数码")
    assert product.price_value() == 1299.0
    assert product.to_row()["price"] == "1,299元"
