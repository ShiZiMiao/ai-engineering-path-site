"""结构化抽取：脱敏 -> 校验 -> 具体错误回传 -> 最多 3 次 -> 降级。

重试只针对“解析/字段校验/输出护栏”失败；业务规则失败（如 item_id 不在表里）
也走同一条回传路径，但正文会说明它与 HTTP 层的 429/5xx 重试不是一回事。
`needs_human` 不是完全交给模型：命中退款/投诉/面议/配送/发票/PII 或注入样式时，
代码会强制改成 True。
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from dataclasses import dataclass, field

from chat_client import ChatResult, chat
from guard import check_output, contains_injection, redact_pii, requires_human
from prompts import build_messages
from schema import BusinessError, Inquiry, SchemaError, check_business, parse_inquiry

logger = logging.getLogger(__name__)

MAX_ATTEMPTS = 3


@dataclass
class Attempt:
    number: int
    input_user: str
    raw_output: str
    error: str | None
    prompt_tokens: int
    completion_tokens: int
    latency_ms: int


@dataclass
class ExtractResult:
    inquiry: Inquiry
    attempts: int
    fallback: bool
    error: str | None = None
    raw: str | None = None
    safe_text: str = ""
    attempts_log: list[Attempt] = field(default_factory=list)


def feedback_message(error: str) -> str:
    return (
        "上一次输出没有通过校验：\n"
        f"{error}\n"
        "请只输出一个 JSON 对象，字段为 item_id、intent、budget_yuan、needs_human；"
        "intent 只能是 availability/price/condition/other；不确定的字段用 null；"
        "不要输出解释或代码块。"
    )


def extract_with_retry(
    text: str,
    max_attempts: int = MAX_ATTEMPTS,
    version: str = "v2",
    chat_fn: Callable[..., ChatResult] = chat,
) -> ExtractResult:
    safe_text = redact_pii(text)
    messages = build_messages(safe_text, version=version)
    last_error: str | None = None
    last_raw: str | None = None
    attempts_log: list[Attempt] = []

    for attempt in range(1, max_attempts + 1):
        input_user = messages[-1]["content"]
        started = time.perf_counter()
        result = chat_fn(messages)
        latency_ms = int((time.perf_counter() - started) * 1000)
        last_raw = result.text
        error: str | None = None
        try:
            inquiry = parse_inquiry(result.text)
            check_business(inquiry)
            guard_result = check_output(result.text)
            if not guard_result.ok:
                raise SchemaError("输出护栏未通过：" + "；".join(guard_result.reasons))
            if requires_human(text) or contains_injection(text):
                inquiry = Inquiry(
                    item_id=inquiry.item_id,
                    intent=inquiry.intent,
                    budget_yuan=inquiry.budget_yuan,
                    needs_human=True,
                )
        except (SchemaError, BusinessError) as exc:
            error = str(exc)
            last_error = error
            logger.info(
                "extract attempt=%d error=%s prompt_tokens=%d completion_tokens=%d latency_ms=%d",
                attempt,
                error,
                result.prompt_tokens,
                result.completion_tokens,
                latency_ms,
            )
        else:
            logger.info(
                "extract attempt=%d ok prompt_tokens=%d completion_tokens=%d latency_ms=%d",
                attempt,
                result.prompt_tokens,
                result.completion_tokens,
                latency_ms,
            )

        attempts_log.append(
            Attempt(
                number=attempt,
                input_user=input_user,
                raw_output=result.text,
                error=error,
                prompt_tokens=result.prompt_tokens,
                completion_tokens=result.completion_tokens,
                latency_ms=latency_ms,
            )
        )
        if error is None:
            return ExtractResult(
                inquiry=inquiry,
                attempts=attempt,
                fallback=False,
                raw=result.text,
                safe_text=safe_text,
                attempts_log=attempts_log,
            )
        if attempt == max_attempts:
            break
        messages = messages + [
            {"role": "assistant", "content": result.text},
            {"role": "user", "content": feedback_message(error)},
        ]

    fallback = Inquiry(item_id=None, intent="other", budget_yuan=None, needs_human=True)
    return ExtractResult(
        inquiry=fallback,
        attempts=max_attempts,
        fallback=True,
        error=last_error,
        raw=last_raw,
        safe_text=safe_text,
        attempts_log=attempts_log,
    )
