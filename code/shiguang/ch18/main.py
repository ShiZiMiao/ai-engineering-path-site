"""第 18 章：typed 版本、verbose 与运行时演示。"""

import sys
from pathlib import Path
from typing import cast

from models import RawRow
from report import load_products, print_rows, summarize, summary_to_json
from sources import CsvSource

DATA_PATH = Path(__file__).with_name("products.csv")


def run_typed(verbose: bool) -> int:
    products = load_products(CsvSource(DATA_PATH))
    if verbose:
        print_rows(products)
    print(summary_to_json(summarize(products)))
    return 0


def run_demo() -> int:
    """演示 cast 如何让检查器闭嘴：price 是 int，不是 RawRow 要求的 str。"""
    raw = cast(
        RawRow,
        {
            "item_id": "SP001",
            "title": "机械键盘",
            "price": 300,  # 不是 str；不 cast 时 mypy 会报
            "condition": "九成新",
            "category": "数码",
        },
    )
    print(raw["price"])
    return 0


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    if not args:
        print("用法：python main.py typed [--verbose] | demo")
        return 2
    if args[0] == "typed":
        return run_typed("--verbose" in args[1:])
    if args[0] == "demo":
        return run_demo()
    print(f"未知模式：{args[0]}")
    print("用法：python main.py typed [--verbose] | demo")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
