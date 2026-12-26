"""A5 只读事实：8 件教学商品与 4 条退换货规则。

与 A1–A4 同一口径：不新增商品、规则、ID、字段或 seed，不写入任何数据文件。
"""

from __future__ import annotations

from typing import Any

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


def price_yuan_from_text(price_text: str) -> int | None:
    """把已登记价格文本转成整数元；面议返回 None（接口表示，不改原字段）。"""
    if not price_text.endswith("元"):
        return None
    digits = price_text[: -len("元")]
    return int(digits) if digits.isdigit() else None


def item_payload(item: dict[str, str]) -> dict[str, Any]:
    payload: dict[str, Any] = dict(item)
    payload["price_yuan"] = price_yuan_from_text(item["price"])
    return payload
