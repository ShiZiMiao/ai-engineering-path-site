import csv
import logging

from cleaner import ProductCleaner
from main import build_report


def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s %(name)s: %(message)s",
    )
    with open("products_new.csv", "r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))

    cleaner = ProductCleaner(rows)
    products, skipped = cleaner.clean()
    report = build_report(len(rows), products, skipped)
    print(f"有效 {len(products)} 件，跳过 {len(skipped)} 行")
    print(f"平均挂牌价：{report['average_price']:.2f} 元")


if __name__ == "__main__":
    main()
