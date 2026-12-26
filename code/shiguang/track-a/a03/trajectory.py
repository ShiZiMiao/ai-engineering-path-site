"""A3 执行轨迹记录与本地 token 估算。

轨迹是一步一步的结构化记录：node / event / tool / args / detail；
它不是案例数据，也不当 gold，只用于排错与轨迹评测。
（文件名为 trajectory，避免与标准库模块 trace 同名。）
"""

from __future__ import annotations

import json
import re
from typing import Any

from schemas import AgentState


def estimate_tokens(text: str) -> int:
    """本地 token 估算：CJK 字符按 1 个、ASCII 词按 1 个；不是真实 tokenizer 读数。"""
    cjk = sum(1 for ch in text if "\u4e00" <= ch <= "\u9fff")
    ascii_words = len(re.findall(r"[A-Za-z0-9_]+", text))
    return cjk + ascii_words


def append_trace(
    state: AgentState,
    node: str,
    event: str,
    tool: str | None = None,
    args: dict[str, Any] | None = None,
    detail: dict[str, Any] | None = None,
) -> dict[str, Any]:
    entry: dict[str, Any] = {
        "seq": len(state.trace) + 1,
        "node": node,
        "event": event,
        "tool": tool,
        "args": args,
        "detail": detail or {},
    }
    state.trace.append(entry)
    return entry


def format_trace(trace: list[dict[str, Any]]) -> str:
    lines: list[str] = []
    for item in trace:
        tool = f" tool={item['tool']}" if item.get("tool") else ""
        args = f" args={json.dumps(item['args'], ensure_ascii=False)}" if item.get("args") else ""
        detail = json.dumps(item.get("detail") or {}, ensure_ascii=False)
        lines.append(f"{item['seq']:02d} [{item['node']}] {item['event']}{tool}{args} {detail}")
    return "\n".join(lines)
