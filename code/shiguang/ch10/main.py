"""第 10 章 Git 练习：按价格上限筛选商品并打印摘要。

运行：python main.py
"""

from pathlib import Path

from report import filter_rows, load_rows, parse_price, summarize

DATA_PATH = Path(__file__).with_name("products.csv")
MAX_PRICE = 200


def main():
    try:
        rows = load_rows(DATA_PATH)
    except OSError as exc:
        print(f"读取失败：{exc}")
        return

    valid = [row for row in rows if parse_price(row["price"]) is not None]
    skipped = [row for row in rows if parse_price(row["price"]) is None]
    picked = filter_rows(rows, MAX_PRICE)
    count, average = summarize(picked)

    print(f"读取 {len(rows)} 行，{len(valid)} 件有有效价格")
    print(f"价格上限 {MAX_PRICE} 元：{count} 件，均价 {average:.2f} 元")
    for row in skipped:
        print(f"跳过：{row['item_id']}（{row['price']}）")


if __name__ == "__main__":
    main()
