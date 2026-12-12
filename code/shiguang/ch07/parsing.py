import logging
import re
from dataclasses import dataclass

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


@dataclass
class Product:
    item_id: str
    title: str
    price: str
    condition: str
    category: str

    def __post_init__(self):
        # 构造时校验：5 个字段非空，价格可解析且不为负
        if not isinstance(self.item_id, str) or self.item_id.strip() == "":
            raise ValueError("字段为空：item_id")
        if not isinstance(self.title, str) or self.title.strip() == "":
            raise ValueError("字段为空：title")
        if not isinstance(self.price, str) or self.price.strip() == "":
            raise ValueError("字段为空：price")
        if not isinstance(self.condition, str) or self.condition.strip() == "":
            raise ValueError("字段为空：condition")
        if not isinstance(self.category, str) or self.category.strip() == "":
            raise ValueError("字段为空：category")
        if self.price_value() < 0:
            raise ValueError(f"价格为负：{self.price}")

    def price_value(self):
        # 把原始价格文本解析成数值；解析失败就报错，不返回 0
        value = parse_price(self.price)
        if value is None:
            raise ValueError(f"价格无法解析：{self.price}")
        return value

    def to_row(self):
        # 转回 CSV 的 5 列；price 保留原始文本
        return {
            "item_id": self.item_id,
            "title": self.title,
            "price": self.price,
            "condition": self.condition,
            "category": self.category,
        }


def parse_product(row):
    # 校验一行 CSV 的形状：多列、缺字段都抛 ValueError
    if None in row:
        raise ValueError("字段过多：多出列")
    values = {}
    for name in ("item_id", "title", "price", "condition", "category"):
        value = row.get(name)
        if value is None or value.strip() == "":
            raise ValueError(f"字段缺失：{name}")
        values[name] = value.strip()
    return Product(
        item_id=values["item_id"],
        title=values["title"],
        price=values["price"],
        condition=values["condition"],
        category=values["category"],
    )
