"""第 13 章：按价格上限筛选商品并打印摘要。"""

import logging
from pathlib import Path

from logging_setup import setup_logging
from report import filter_rows, load_rows, parse_price, summarize
from settings import max_price

DATA_PATH = Path(__file__).with_name("products.csv")
logger = logging.getLogger(__name__)


def main() -> int:
    setup_logging()
    try:
        limit = max_price()
        rows = load_rows(DATA_PATH)
    except (OSError, ValueError) as exc:
        logger.error("启动失败：%s", exc)
        return 1

    valid = [row for row in rows if parse_price(row["price"]) is not None]
    skipped = [row for row in rows if parse_price(row["price"]) is None]
    picked = filter_rows(rows, limit)
    count, average = summarize(picked)

    logger.info("读取 %d 行，%d 件有有效价格", len(rows), len(valid))
    logger.info("价格上限 %.0f 元：%d 件，均价 %.2f 元", limit, count, average)
    for row in skipped:
        logger.warning("跳过：%s（%s）", row["item_id"], row["price"])

    print(f"读取 {len(rows)} 行，{len(valid)} 件有有效价格")
    print(f"价格上限 {limit:.0f} 元：{count} 件，均价 {average:.2f} 元")
    for row in skipped:
        print(f"跳过：{row['item_id']}（{row['price']}）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
