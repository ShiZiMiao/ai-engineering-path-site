"""第 18 章：故意保留的坏味道基线；不参与 mypy strict。"""

import csv
import json
import sys
from pathlib import Path

DATA_PATH = Path(__file__).with_name("products.csv")


def build_report(path=DATA_PATH, verbose=False, rows=[]):
    with open(path, encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            rows.append(row)

    count = 0
    total = 0.0
    for row in rows:
        text = row["price"].replace(",", "").replace("元", "")
        if text == "面议":
            price = None
        else:
            price = float(text)
        if price is not None and price >= 0:
            count = count + 1
            total = total + price
        if verbose:
            print(row["item_id"], row["title"], price)

    max_price = None
    for row in rows:
        text = row["price"].replace(",", "").replace("元", "")
        if text == "面议":
            price = None
        else:
            price = float(text)
        if price is not None and price >= 0:
            if max_price is None or price > max_price:
                max_price = price

    average = total / count if count else 0.0
    report = {
        "count": count,
        "total": total,
        "average": average,
        "max_price": max_price,
    }
    return report


def main(argv=None):
    args = argv if argv is not None else sys.argv[1:]
    verbose = "--verbose" in args
    report = build_report(DATA_PATH, verbose)
    print(json.dumps(report, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
