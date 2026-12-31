"""第 8 章综合演示：在 8 行商品表上跑查重、排序、配对、滑窗、二分和递归。

运行：python main.py
"""

from pathlib import Path

from algorithms import (
    find_pair_sum,
    has_duplicate_title,
    longest_window_under,
    lower_bound,
    recursive_total,
)
from data import load_rows

DATA_PATH = Path(__file__).with_name("products.csv")


def parse_price(text):
    text = text.strip()
    if text in ("", "面议"):
        return None
    text = text.removeprefix("￥")
    text = text.removesuffix("元")
    text = text.replace(",", "")
    try:
        value = float(text)
    except ValueError:
        return None
    if value < 0:
        return None
    return value


def price_value(row):
    return parse_price(row["price"])


def main():
    try:
        rows, skipped = load_rows(DATA_PATH)
    except OSError as exc:
        print(f"读取失败：{exc}")
        return

    total_rows = len(rows) + len(skipped)
    titles = [row["title"] for row in rows]
    prices = []
    for line_no, row in enumerate(rows, start=2):
        value = price_value(row)
        if value is None:
            skipped.append(
                {
                    "row": line_no,
                    "item_id": row["item_id"],
                    "reason": f"价格无法解析：{row['price']}",
                }
            )
        else:
            prices.append(value)

    print(f"读取 {total_rows} 行，有效 {len(prices)} 件，跳过 {len(skipped)} 行")
    if prices:
        average_price = sum(prices) / len(prices)
    else:
        average_price = 0.0
    print(f"平均挂牌价：{average_price:.2f} 元")
    duplicate = "有" if has_duplicate_title(titles) else "无"
    print(f"重复标题：{duplicate}")

    sorted_for_pair = sorted(prices)
    sorted_for_bound = sorted(prices)
    print("价格排序：" + " ".join(f"{price:.1f}" for price in sorted_for_pair))

    pair = find_pair_sum(sorted_for_pair, 570)
    if pair is None:
        print("两件总价 570：无解")
    else:
        print(f"两件总价 570：{pair[0]:.1f} + {pair[1]:.1f}")

    print(f"预算 500 最长连续：{longest_window_under(prices, 500)} 件")
    print(f"预算 200 最长连续：{longest_window_under(prices, 200)} 件")

    index = lower_bound(sorted_for_bound, 100)
    price = sorted_for_bound[index]
    print(f"第一个不低于 100 元的价格：{price:.1f}（下标 {index}）")

    total = recursive_total(prices)
    print(f"递归求和：{total:.1f}（与 sum 一致：{total == sum(prices)}）")

    if skipped:
        print("跳过明细：")
        for item in skipped:
            print(f"  第 {item['row']} 行 {item['item_id']}：{item['reason']}")


if __name__ == "__main__":
    main()
