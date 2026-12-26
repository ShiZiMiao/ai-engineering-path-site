"""第 25 章对话客户端：只做一次非流式 `POST /v1/chat/completions`。

HTTP 细节在第 23 章，messages/多轮在第 24 章；本章关心的是页面如何调用
这一层，以及换后端时只改配置、不改页面。流式留给第 26 章。
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

import requests

import config

logger = logging.getLogger(__name__)


class ChatError(RuntimeError):
    """调用失败；`retryable` 只表示传输层是否值得再试。"""

    def __init__(self, status: int, code: str, message: str, retryable: bool = False):
        super().__init__(f"{status} {code}: {message}")
        self.status = status
        self.code = code
        self.message = message
        self.retryable = retryable


@dataclass
class ChatResult:
    text: str
    prompt_tokens: int
    completion_tokens: int
    raw: dict[str, Any]


def chat(
    messages: list[dict[str, str]],
    temperature: float = 0.0,
    max_tokens: int | None = None,
) -> ChatResult:
    payload = {
        "model": config.chat_model(),
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens if max_tokens is not None else config.max_output_tokens(),
    }
    headers = {"Content-Type": "application/json"}
    key = config.chat_key()
    if key:
        headers["Authorization"] = f"Bearer {key}"

    try:
        resp = requests.post(
            f"{config.chat_base()}/v1/chat/completions",
            json=payload,
            headers=headers,
            timeout=config.timeout_s(),
        )
    except requests.RequestException as exc:
        logger.warning("chat connection_error")
        raise ChatError(0, "connection_error", f"连接失败：{exc}", retryable=True) from exc

    if resp.status_code >= 400:
        logger.warning("chat http_error status=%s", resp.status_code)
        code = "http_error"
        message = resp.text[:200]
        try:
            error = resp.json().get("error", {})
            code = str(error.get("code", code))
            message = str(error.get("message", message))
        except (ValueError, AttributeError):
            pass
        retryable = resp.status_code == 429 or resp.status_code >= 500
        raise ChatError(resp.status_code, code, message, retryable=retryable)

    try:
        body: dict[str, Any] = resp.json()
    except ValueError as exc:
        logger.warning("chat not_json status=%s", resp.status_code)
        raise ChatError(resp.status_code, "not_json", "响应不是 JSON") from exc

    try:
        text = body["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        logger.warning("chat bad_shape status=%s", resp.status_code)
        raise ChatError(
            resp.status_code, "bad_shape", "响应缺少 choices[0].message.content"
        ) from exc

    usage = body.get("usage", {})
    return ChatResult(
        text=str(text),
        prompt_tokens=int(usage.get("prompt_tokens", 0)),
        completion_tokens=int(usage.get("completion_tokens", 0)),
        raw=body,
    )
