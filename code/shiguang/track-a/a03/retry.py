"""A3 校验与错误回传：解析模型输出、校验工具参数、组织反馈与最大重试。

校验口径与第 60 章一致：JSON 合法 ≠ schema 合法 ≠ 业务有效；
参数校验失败把 Pydantic 的 `loc`/`msg`/`type` 压成模型可读的错误回传。
"""

from __future__ import annotations

import json
from typing import Any

from pydantic import ValidationError

from mock_tools import TOOL_SPECS, tool_names


def error_feedback(
    code: str,
    message: str,
    *,
    fields: list[dict[str, str]] | None = None,
    available_tools: list[str] | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {"code": code, "message": message}
    if fields:
        payload["fields"] = fields
    if available_tools:
        payload["available_tools"] = available_tools
    return {"ok": False, "error": payload}


def validation_fields(exc: ValidationError) -> list[dict[str, str]]:
    """把 Pydantic ValidationError 压成 loc/msg/type 三元组列表。"""
    fields: list[dict[str, str]] = []
    for err in exc.errors():
        loc = ".".join(str(part) for part in err.get("loc", ())) or "(root)"
        fields.append(
            {"loc": loc, "msg": str(err.get("msg", "")), "type": str(err.get("type", ""))}
        )
    return fields


def parse_model_output(raw: str) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    """解析 Mock LLM 的原始输出；成功返回 (obj, None)，失败返回 (None, error_feedback)。"""
    try:
        obj = json.loads(raw)
    except json.JSONDecodeError as exc:
        return None, error_feedback("bad_json", f"不是合法 JSON：{exc.msg}")
    if not isinstance(obj, dict):
        return None, error_feedback("bad_json", "顶层必须是 JSON 对象")
    kind = obj.get("type")
    if kind == "final":
        if not isinstance(obj.get("answer"), str) or not obj["answer"].strip():
            return None, error_feedback("bad_final", "final 需要非空的 answer 字符串")
        return obj, None
    if kind == "tool_call":
        tool = obj.get("tool")
        args = obj.get("args")
        if not isinstance(tool, str) or not tool.strip():
            return None, error_feedback("bad_tool_call", "tool_call 缺少 tool 字符串")
        if tool not in TOOL_SPECS:
            return None, error_feedback(
                "unknown_tool",
                f"工具 {tool} 不存在",
                available_tools=tool_names(),
            )
        if not isinstance(args, dict):
            return None, error_feedback(
                "bad_tool_call",
                "tool_call 的 args 必须是 JSON 对象",
                available_tools=None,
            )
        try:
            validated = TOOL_SPECS[tool].args_model.model_validate(args)
        except ValidationError as exc:
            return None, error_feedback(
                "validation_error",
                f"工具 {tool} 的参数没有通过 schema 校验",
                fields=validation_fields(exc),
            )
        return {"type": "tool_call", "tool": tool, "args": validated.model_dump()}, None
    return None, error_feedback("bad_type", "type 只能是 tool_call 或 final")


def feedback_message(feedback: dict[str, Any]) -> str:
    """把错误反馈拼成一条可回传给模型的消息；只带字段路径与要求，不带用户原文。"""
    error = feedback.get("error", {})
    parts = [f"上一次输出没有通过校验（{error.get('code', 'error')}）：{error.get('message', '')}"]
    for field in error.get("fields", []):
        parts.append(f"- 字段 {field['loc']}: {field['msg']} ({field['type']})")
    if error.get("available_tools"):
        parts.append("- 可用工具：" + ", ".join(error["available_tools"]))
    parts.append("请只输出一个 JSON 对象：tool_call 或 final。")
    return "\n".join(parts)


def call_key(tool: str, args: dict[str, Any]) -> str:
    """规范化 tool+args 的 key，用于重复调用检测与幂等。"""
    return f"{tool}:{json.dumps(args, ensure_ascii=False, sort_keys=True)}"
