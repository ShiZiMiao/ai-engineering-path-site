"""A10 token 预算：估算 token、窗口减输出预留、保留 system 与当前 user 的裁剪。

口径：
- estimate_tokens 沿用 A3 的本地估算（CJK 字符 + ASCII 词各按 1 个），只用于预算，不是账单；
- usage_tokens 才是账单口径；两者不混写；
- prompt_budget = context_window_est - output_reserve，output_reserve 必须大于 0；
- 连 system + 当前 user 都超预算时返回 over_budget，不静默截断。
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any


class BudgetError(ValueError):
    """预算参数非法（如输出预留为 0，或窗口不大于输出预留）。"""


def estimate_tokens(text: str) -> int:
    """本地 token 估算：CJK 字符按 1 个、ASCII 词按 1 个；不是真实 tokenizer 读数。"""
    cjk = sum(1 for ch in text if "\u4e00" <= ch <= "\u9fff")
    ascii_words = len(re.findall(r"[A-Za-z0-9_]+", text))
    return cjk + ascii_words


@dataclass(frozen=True)
class Budget:
    context_window_est: int
    output_reserve: int
    prompt_budget: int


@dataclass(frozen=True)
class FitResult:
    status: str  # "ok" | "over_budget"
    kept: list[dict[str, Any]]
    dropped: list[dict[str, Any]]
    tokens_est: int
    truncated: bool


def compute_budget(context_window_est: int, output_reserve: int) -> Budget:
    """prompt 预算 = 上下文窗口估算 − 输出预留。"""
    if context_window_est <= 0:
        raise BudgetError("context_window_est 必须大于 0")
    if output_reserve <= 0:
        raise BudgetError("output_reserve 必须大于 0；输出预留为 0 会让模型没有输出空间")
    if context_window_est <= output_reserve:
        raise BudgetError("context_window_est 必须大于 output_reserve")
    return Budget(
        context_window_est=context_window_est,
        output_reserve=output_reserve,
        prompt_budget=context_window_est - output_reserve,
    )


def count_messages_tokens(messages: list[dict[str, Any]]) -> int:
    return sum(estimate_tokens(str(message.get("content", ""))) for message in messages)


def _split_pinned(
    messages: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    if not messages:
        raise ValueError("messages 不能为空")
    systems = [dict(message) for message in messages if message.get("role") == "system"]
    non_system = [dict(message) for message in messages if message.get("role") != "system"]
    last_user_index = -1
    for index, message in enumerate(non_system):
        if message.get("role") == "user":
            last_user_index = index
    if last_user_index == -1:
        raise ValueError("messages 至少需要一条 user 消息作为当前提问")
    if last_user_index != len(non_system) - 1:
        raise ValueError("最后一条非 system 消息必须是当前 user，后面不能再跟历史")
    history = non_system[:last_user_index]
    current = non_system[last_user_index]
    return systems, history, current


def pinned_tokens(messages: list[dict[str, Any]]) -> int:
    """system + 当前 user 的估算 token（裁剪时不可丢的部分）。"""
    systems, _history, current = _split_pinned(messages)
    return count_messages_tokens(systems + [current])


def fit_messages(messages: list[dict[str, Any]], prompt_budget: int) -> FitResult:
    """保留 system 与当前 user，从最旧的一对 user/assistant 开始丢，直到不超预算。"""
    if prompt_budget <= 0:
        raise BudgetError("prompt_budget 必须大于 0")
    systems, history, current = _split_pinned(messages)
    pinned = systems + [current]
    pinned_count = count_messages_tokens(pinned)
    if pinned_count > prompt_budget:
        return FitResult(
            status="over_budget",
            kept=pinned,
            dropped=history,
            tokens_est=pinned_count,
            truncated=False,
        )
    remaining = list(history)
    dropped: list[dict[str, Any]] = []
    while remaining:
        if pinned_count + count_messages_tokens(remaining) <= prompt_budget:
            break
        if (
            len(remaining) >= 2
            and remaining[0].get("role") == "user"
            and remaining[1].get("role") == "assistant"
        ):
            dropped.extend(remaining[:2])
            remaining = remaining[2:]
        else:
            dropped.append(remaining[0])
            remaining = remaining[1:]
    kept = systems + remaining + [current]
    return FitResult(
        status="ok",
        kept=kept,
        dropped=dropped,
        tokens_est=count_messages_tokens(kept),
        truncated=bool(dropped),
    )
