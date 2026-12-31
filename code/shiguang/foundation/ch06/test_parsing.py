# ruff: noqa: I001, RUF100
import pytest

from parsing import clean_rows, parse_price, parse_product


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


def test_clean_rows_skips_bad_price():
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
    products, skipped = clean_rows(rows)
    assert len(products) == 1
    assert len(skipped) == 1
    assert skipped[0]["item_id"] == "SP010"
    assert skipped[0]["row"] == 2
