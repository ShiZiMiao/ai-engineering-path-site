"""输出模式与校验：先 `json.loads`，再交给 Pydantic，最后做业务检查。

schema 合法不等于业务有效：`item_id="SP999"` 可以过 Pydantic，但它不在
商品表里；这一层由 `check_business` 处理，不混进字段类型校验。
"""

from __future__ import annotations

import json
from typing import Literal

from pydantic import BaseModel, Field, ValidationError

from data import ITEMS


class Inquiry(BaseModel):
    item_id: str | None = None
    intent: Literal["availability", "price", "condition", "other"]
    budget_yuan: int | None = Field(default=None, ge=0)
    needs_human: bool


class SchemaError(ValueError):
    """原始输出不是合法 JSON，或不符合 `Inquiry` 的字段/类型。"""

    def __init__(self, detail: str):
        super().__init__(detail)
        self.detail = detail


class BusinessError(ValueError):
    """schema 合法，但业务规则不通过。"""


def format_validation_error(exc: ValidationError) -> str:
    parts: list[str] = []
    for error in exc.errors():
        location = ".".join(str(item) for item in error["loc"]) or "(root)"
        parts.append(f"{location}: {error['msg']} [{error['type']}]")
    return "；".join(parts)


def parse_inquiry(raw: str) -> Inquiry:
    """解析 + 校验；错误信息要能直接回传给模型。"""
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise SchemaError(f"输出不是合法 JSON：{exc.msg}（位置 {exc.pos}）") from exc
    try:
        return Inquiry.model_validate(data)
    except ValidationError as exc:
        raise SchemaError(format_validation_error(exc)) from exc


def check_business(inquiry: Inquiry) -> None:
    if inquiry.item_id is not None and all(item["item_id"] != inquiry.item_id for item in ITEMS):
        raise BusinessError(f"item_id 不在商品表中：{inquiry.item_id}")
