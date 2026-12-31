"""构造示例：不是某个 AI 产品的真实输出。默认价格上限是 300。"""

import logging
from pathlib import Path

from logging_setup import setup_logging
from report import filter_by_category, filter_rows, load_rows, parse_price, summarize
from settings import category, max_price

DATA_PATH = Path(__file__).with_name("products.csv")
logger = logging.getLogger(__name__)


def main() -> int:
    setup_logging()
    try:
        limit = max_price()
        wanted = category()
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

    cat_count = 0
    cat_average = 0.0
    if wanted:
        known = {row["category"] for row in rows}
        if wanted not in known:
            logger.warning("品类 %s 不在数据中", wanted)
        picked_category = filter_by_category(picked, wanted)
        cat_count, cat_average = summarize(picked_category)
        logger.info("品类 %s：%d 件，均价 %.2f 元", wanted, cat_count, cat_average)

    for row in skipped:
        logger.warning("跳过：%s（%s）", row["item_id"], row["price"])

    print(f"读取 {len(rows)} 行，{len(valid)} 件有有效价格")
    print(f"价格上限 {limit:.0f} 元：{count} 件，均价 {average:.2f} 元")
    if wanted:
        print(f"品类 {wanted}：{cat_count} 件，均价 {cat_average:.2f} 元")
    for row in skipped:
        print(f"跳过：{row['item_id']}（{row['price']}）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
