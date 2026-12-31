"""第 24 章教学数据：8 件商品与 40 条合成咨询评测集。

8 件商品沿用第 23 章（第 4 章商品表 SP001–SP008，字段见案例圣经 §6.1）。
评测集是合成的教学数据，不是平台真实工单；字段与边界见案例圣经 §6.28。
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import TypedDict


class Item(TypedDict):
    item_id: str
    title: str
    condition: str
    category: str
    price_yuan: int | None


class EvalCase(TypedDict):
    case_id: str
    user_text: str
    item_id_gold: str | None
    intent_gold: str
    budget_gold: int | None
    needs_human_gold: bool
    slice: str
    split: str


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

EVAL_SEED = 2401
EVAL_SET_PATH = Path(__file__).with_name("eval_set.jsonl")


def find_item(item_id: str) -> Item | None:
    for item in ITEMS:
        if item["item_id"] == item_id:
            return item
    return None


def load_eval_set(path: str | Path = EVAL_SET_PATH) -> list[EvalCase]:
    cases: list[EvalCase] = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        cases.append(json.loads(line))
    return cases
