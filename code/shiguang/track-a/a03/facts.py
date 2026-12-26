"""A3 只读事实：8 件教学商品、4 条退换货规则与知识库读取。

只读复用上一章/案例已登记的同一口径：不新增商品、规则、ID、字段或 seed，
不写入任何数据文件；KB 仅在本机存在上一章生成的文件时只读读取，读不到就返回 None。
"""

from __future__ import annotations

import json
from pathlib import Path

PRODUCTS: tuple[dict[str, str], ...] = (
    {
        "item_id": "SP001",
        "title": "机械键盘 87键 箱说齐全",
        "price": "300元",
        "condition": "九成新",
        "category": "数码",
    },
    {
        "item_id": "SP002",
        "title": "家用厨具 非管制刀具",
        "price": "80元",
        "condition": "九成新",
        "category": "生活用品",
    },
    {
        "item_id": "SP003",
        "title": "降噪耳机",
        "price": "450元",
        "condition": "八成新",
        "category": "数码",
    },
    {
        "item_id": "SP004",
        "title": "高等数学教材",
        "price": "25元",
        "condition": "八成新",
        "category": "图书",
    },
    {
        "item_id": "SP005",
        "title": "护眼台灯",
        "price": "45元",
        "condition": "全新",
        "category": "生活用品",
    },
    {
        "item_id": "SP006",
        "title": "折叠书桌",
        "price": "120元",
        "condition": "八成新",
        "category": "家具",
    },
    {
        "item_id": "SP007",
        "title": "布艺沙发",
        "price": "面议",
        "condition": "八成新",
        "category": "家具",
    },
    {
        "item_id": "SP008",
        "title": "蓝牙耳机",
        "price": "199元",
        "condition": "全新",
        "category": "数码",
    },
)

PRODUCTS_BY_ID: dict[str, dict[str, str]] = {item["item_id"]: item for item in PRODUCTS}

POLICY_RULES: dict[str, str] = {
    "return_7d": "7 天无理由退货。",
    "quality_15d": "质量问题 15 天内可退换，需检测。",
    "clock": "计时起点以物流签收时间为准。",
    "no_receipt": "无签收记录时按平台规则兜底。",
}


def default_kb_path() -> Path:
    """上一章生成的知识库路径（只读；不新建、不写入）。"""
    return Path(__file__).resolve().parent.parent / "a02" / "data" / "kb.jsonl"


def load_kb_docs(path: str | Path | None = None) -> list[dict[str, str]] | None:
    """只读读取上一章的 kb.jsonl；文件不存在返回 None，不创建文件。"""
    kb_path = Path(path) if path is not None else default_kb_path()
    if not kb_path.exists():
        return None
    docs: list[dict[str, str]] = []
    for line in kb_path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            docs.append(json.loads(line))
    return docs
