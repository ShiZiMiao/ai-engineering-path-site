"""第 10 章测试：价格解析、筛选与汇总。"""

from pathlib import Path

from report import filter_rows, load_rows, parse_price, summarize

DATA_PATH = Path(__file__).with_name("products.csv")


def test_parse_price_yuan():
    assert parse_price("300元") == 300.0


def test_parse_price_negotiable():
    assert parse_price("面议") is None


def test_filter_limit():
    rows = load_rows(DATA_PATH)
    assert [row["item_id"] for row in filter_rows(rows, 200)] == [
        "SP002",
        "SP004",
        "SP005",
        "SP006",
        "SP008",
    ]


def test_summarize_limit():
    rows = load_rows(DATA_PATH)
    assert summarize(filter_rows(rows, 200)) == (5, 93.8)
