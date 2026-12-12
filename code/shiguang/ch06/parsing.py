import logging
import re

logger = logging.getLogger(__name__)


def parse_price(text):
    # 先去掉千分位逗号，再取第一个数字（可带负号）；找不到数字返回 None
    if text is None:
        return None
    cleaned = text.replace(",", "")
    matches = re.findall(r"-?\d+\.?\d*", cleaned)
    logger.debug("price text=%r cleaned=%r matches=%r", text, cleaned, matches)
    if len(matches) == 0:
        return None
    return float(matches[0])


def parse_product(row):
    # 校验 5 个字段；字段缺失、字段过多、价格无法解析或为负时抛 ValueError
    if None in row:
        raise ValueError("字段过多：多出列")
    values = {}
    for name in ("item_id", "title", "price", "condition", "category"):
        value = row.get(name)
        if value is None or value.strip() == "":
            raise ValueError(f"字段缺失：{name}")
        values[name] = value.strip()

    price_value = parse_price(values["price"])
    if price_value is None:
        raise ValueError(f"价格无法解析：{values['price']}")
    if price_value < 0:
        raise ValueError(f"价格为负：{values['price']}")
    return values


def clean_rows(rows):
    # 逐行清洗；坏行记录行号、商品号和原因，不中断整批
    products = []
    skipped = []
    for line_no, row in enumerate(rows, start=2):
        try:
            products.append(parse_product(row))
        except ValueError as exc:
            skipped.append(
                {
                    "row": line_no,
                    "item_id": (row.get("item_id") or "").strip(),
                    "reason": str(exc),
                }
            )
    return products, skipped
