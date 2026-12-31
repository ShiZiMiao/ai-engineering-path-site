"""上下文预算：估算 token、裁剪历史。

这不是 tokenizer。真实 token 数由模型接口的 `usage` 给出；这里的估算只用于
“先留出预算、别把请求撑爆”的教学演示。中文按 1 字 1 token、ASCII 按 4 字符
1 token 粗估，真实值会随 tokenizer 不同而变化（第 9 章）。
"""

from __future__ import annotations

from math import ceil
from typing import Iterable

MESSAGE_OVERHEAD = 4


class ContextBudgetError(ValueError):
    """system prompt 加当前用户消息已经超过预算。"""


def estimate_tokens(text: str) -> int:
    """粗估一段文本的 token 数；只用于预算，不用于账单。"""
    cjk = sum(1 for ch in text if "\u4e00" <= ch <= "\u9fff")
    ascii_chars = sum(1 for ch in text if ord(ch) < 128)
    other = len(text) - cjk - ascii_chars
    return cjk + ceil(ascii_chars / 4) + other


def estimate_messages(messages: Iterable[dict[str, str]]) -> int:
    total = 0
    for message in messages:
        total += estimate_tokens(str(message.get("content", ""))) + MESSAGE_OVERHEAD
    return total


def fit_history(
    messages: list[dict[str, str]],
    max_prompt_tokens: int,
    reserve_tokens: int = 256,
) -> tuple[list[dict[str, str]], int]:
    """保留 system 与最后一条（当前 user），从最旧的一对开始丢。

    返回 (裁剪后的消息, 丢掉的消息条数)。如果 system + 当前 user 仍然超预算，
    抛 ContextBudgetError；这时应改小 system prompt 或换更大的上下文窗口，
    而不是继续硬塞。
    """
    if max_prompt_tokens <= reserve_tokens:
        raise ContextBudgetError("预算必须大于输出预留")
    budget = max_prompt_tokens - reserve_tokens
    system = [m for m in messages if m.get("role") == "system"]
    rest = [m for m in messages if m.get("role") != "system"]
    if not rest:
        return system, 0

    dropped = 0
    while estimate_messages(system + rest) > budget and len(rest) > 1:
        # 成对丢：user + assistant；最后一条是当前 user，必须保留。
        if len(rest) >= 3 and rest[0].get("role") == "user" and rest[1].get("role") == "assistant":
            rest = rest[2:]
            dropped += 2
        else:
            rest = rest[1:]
            dropped += 1

    if estimate_messages(system + rest) > budget:
        raise ContextBudgetError(
            "system prompt 加当前用户消息超过预算：请缩短 system prompt 或换更大的上下文窗口"
        )
    return system + rest, dropped
