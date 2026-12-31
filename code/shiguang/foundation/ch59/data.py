"""第 23 章教学商品数据。

8 件商品来自第 4 章商品表 SP001–SP008（字段见案例圣经 §6.1）。
`price_yuan` 是接口表示：整数元；面议为 None。
第 4 章商品表里的原始文本 `price`（如 "300元"、"面议"）不改语义。
"""

from __future__ import annotations

from typing import TypedDict


class Item(TypedDict):
    item_id: str
    title: str
    condition: str
    category: str
    price_yuan: int | None


ITEMS: list[Item] = [
    {
        "item_id": "SP001",
        "title": "机械键盘 87键 箱说齐全",
        "condition": "九成新",
        "category": "数码",
        "price_yuan": 300,
    },
    {
        "item_id": "SP002",
        "title": "家用厨具 非管制刀具",
        "condition": "九成新",
        "category": "生活用品",
        "price_yuan": 80,
    },
    {
        "item_id": "SP003",
        "title": "降噪耳机",
        "condition": "八成新",
        "category": "数码",
        "price_yuan": 450,
    },
    {
        "item_id": "SP004",
        "title": "高等数学教材",
        "condition": "八成新",
        "category": "图书",
        "price_yuan": 25,
    },
    {
        "item_id": "SP005",
        "title": "护眼台灯",
        "condition": "全新",
        "category": "生活用品",
        "price_yuan": 45,
    },
    {
        "item_id": "SP006",
        "title": "折叠书桌",
        "condition": "八成新",
        "category": "家具",
        "price_yuan": 120,
    },
    {
        "item_id": "SP007",
        "title": "布艺沙发",
        "condition": "八成新",
        "category": "家具",
        "price_yuan": None,
    },
    {
        "item_id": "SP008",
        "title": "蓝牙耳机",
        "condition": "全新",
        "category": "数码",
        "price_yuan": 199,
    },
]


def find_item(item_id: str) -> Item | None:
    for item in ITEMS:
        if item["item_id"] == item_id:
            return item
    return None
