"""第 16 章：单元、集成、参数化与回归。"""

from pathlib import Path

import pytest

from report import (
    filter_by_category,
    filter_rows,
    iter_by_category,
    iter_filtered,
    iter_rows,
    load_rows,
    parse_price,
    summarize,
)

DATA_PATH = Path(__file__).parents[1] / "products.csv"


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("300元", 300.0),
        ("面议", None),
        ("-300元", None),
    ],
)
def test_parse_price(text: str, expected: float | None) -> None:
    assert parse_price(text) == expected


def test_parse_price_thousands_separator_regression() -> None:
    """第 6 章修过的千分位解析，防止再次回退。"""
    assert parse_price("1,299元") == 1299.0


def test_filter_and_summarize(tmp_path: Path) -> None:
    csv_path = tmp_path / "products.csv"
    csv_path.write_text(
        "item_id,title,price,condition,category\n"
        "SP001,机械键盘,300元,九成新,数码\n"
        "SP002,家用厨具,80元,九成新,生活用品\n",
        encoding="utf-8",
    )
    rows = load_rows(csv_path)
    assert [row["item_id"] for row in filter_rows(rows, 200)] == ["SP002"]
    assert summarize(filter_rows(rows, 200)) == (1, 80.0)


def test_main_table_default_limit() -> None:
    rows = load_rows(DATA_PATH)
    assert summarize(filter_rows(rows, 200)) == (5, 93.8)


def test_iter_rows_matches_load_rows() -> None:
    assert list(iter_rows(DATA_PATH)) == load_rows(DATA_PATH)


def test_iter_filtered_matches_filter_rows() -> None:
    rows = load_rows(DATA_PATH)
    assert list(iter_filtered(rows, 200)) == filter_rows(rows, 200)


def test_iter_by_category_matches_filter_by_category() -> None:
    rows = load_rows(DATA_PATH)
    assert list(iter_by_category(rows, "数码")) == filter_by_category(rows, "数码")


def test_summarize_accepts_generator() -> None:
    assert summarize(iter_filtered(iter_rows(DATA_PATH), 200)) == (5, 93.8)
