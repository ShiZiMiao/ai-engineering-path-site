import pytest

from models import Product, parse_price
from report import summarize


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("300元", 300.0),
        ("1,299元", 1299.0),
        ("面议", None),
        (None, None),
        ("", None),
        ("-5元", None),
        ("abc", None),
    ],
)
def test_parse_price(text: str | None, expected: float | None) -> None:
    assert parse_price(text) == expected


def test_summarize_counts_only_numeric_prices() -> None:
    products = [
        Product("SP001", "键盘", "300元", "九成新", "数码"),
        Product("SP007", "沙发", "面议", "八成新", "家具"),
        Product("SP008", "耳机", "199元", "全新", "数码"),
    ]
    summary = summarize(products)
    assert summary.count == 2
    assert summary.total == 499.0
    assert summary.average == 249.5
    assert summary.max_price == 300.0


def test_summarize_empty() -> None:
    summary = summarize([])
    assert summary.count == 0
    assert summary.total == 0.0
    assert summary.average == 0.0
    assert summary.max_price is None
