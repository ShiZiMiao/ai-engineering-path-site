"""第 18 章：商品数据的形状与领域对象。"""

from dataclasses import dataclass
from typing import TypedDict

FACE_TO_FACE = "面议"


class RawRow(TypedDict):
    """CSV 一行的原始形状：5 个字段都是字符串。"""

    item_id: str
    title: str
    price: str
    condition: str
    category: str


class SummaryDict(TypedDict):
    """报告输出形状：给 json.dumps 用的普通 dict。"""

    count: int
    total: float
    average: float
    max_price: float | None


@dataclass(frozen=True)
class Product:
    """清洗后的商品；字段沿用第 4 章以来的 5 个 CSV 列。"""

    item_id: str
    title: str
    price: str
    condition: str
    category: str

    def price_value(self) -> float | None:
        """把原始价格转成数值；面议、负数或无法解析时返回 None。"""
        return parse_price(self.price)


@dataclass(frozen=True)
class Summary:
    """报告汇总；空输入时 count/total/average 为 0，max_price 为 None。"""

    count: int
    total: float
    average: float
    max_price: float | None

    def to_dict(self) -> SummaryDict:
        return {
            "count": self.count,
            "total": self.total,
            "average": self.average,
            "max_price": self.max_price,
        }


def parse_price(text: str | None) -> float | None:
    """解析价格文本；None、“面议”、负数、空串或非数字返回 None。"""
    if text is None or not text or text == FACE_TO_FACE:
        return None
    cleaned = text.replace(",", "").replace("元", "").strip()
    try:
        value = float(cleaned)
    except ValueError:
        return None
    return value if value >= 0 else None
