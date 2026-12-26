"""A5 service 层：基于只读教学事实的教学桩 handler。

A4 接入点说明（注释）：真实项目会在 consult / escalate 进入业务前调用 A4 的输入护栏与
工具授权策略，在返回前调用输出护栏与脱敏审计；本章不复制 A4 的 guard.py / policy.py /
audit.py，也不重讲五层护栏，只保留 service 层接入边界。
"""

from __future__ import annotations

from typing import Any

from errors import AppError
from facts import PRODUCTS, PRODUCTS_BY_ID, item_payload


def list_items() -> list[dict[str, Any]]:
    return [item_payload(item) for item in PRODUCTS]


def get_item_payload(item_id: str) -> dict[str, Any]:
    item = PRODUCTS_BY_ID.get(item_id)
    if item is None:
        raise AppError(404, "not_found", "商品不存在")
    return item_payload(item)


def consult(item_id: str, question: str) -> dict[str, Any]:
    # A4 接入点：真实项目在此先过输入护栏/脱敏，再进入模型或业务逻辑；返回前过输出护栏。
    if not any(char.isalnum() for char in question):
        raise AppError(400, "bad_request", "question 至少需要包含一个文字或数字")
    item = get_item_payload(item_id)
    answer = (
        f"{item['title']}：成色{item['condition']}，挂牌价 {item['price']}。"
        "（教学桩回复，不是模型输出，不新增平台规则）"
    )
    return {"item_id": item_id, "answer": answer, "stub": True}
