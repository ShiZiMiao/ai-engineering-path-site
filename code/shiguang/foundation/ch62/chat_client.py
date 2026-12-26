"""第 26 章对话客户端：流式增量、状态码分类、首段前重试。

非流式 `chat()` 保留第 25 章的整段返回；`chat_stream()` 把 SSE 的
`choices[0].delta.content` 逐段交给页面。HTTP/SSE 分帧在第 23 章讲过，
本章只在应用层做三件事：增量、完成判定、失败恢复。
"""

from __future__ import annotations

import json
import logging
import random
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Any, Callable, Iterator
from urllib.parse import urlparse

import requests

import config
from errors import ChatError, known_codes
from logging_setup import get_logger, log_event

logger = get_logger(__name__)

CONNECT_TIMEOUT_S = 3.05
RETRY_WAIT_CAP_S = 5.0
RETRY_AFTER_CAP_S = 5.0

RetryCallback = Callable[[int, ChatError, float], None]
SleepFn = Callable[[float], None]


@dataclass
class ChatResult:
    text: str
    prompt_tokens: int
    completion_tokens: int
    raw: dict[str, Any]


def _host() -> str:
    return urlparse(config.chat_base()).netloc or config.chat_base()


def _headers() -> dict[str, str]:
    headers = {"Content-Type": "application/json"}
    key = config.chat_key()
    if key:
        headers["Authorization"] = f"Bearer {key}"
    return headers


def _payload(
    messages: list[dict[str, str]],
    temperature: float,
    max_tokens: int | None,
    stream: bool,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "model": config.chat_model(),
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens if max_tokens is not None else config.max_output_tokens(),
    }
    if stream:
        payload["stream"] = True
    return payload


def _code_for_status(status: int) -> str:
    if status == 401:
        return "auth"
    if status == 403:
        return "forbidden"
    if status == 404:
        return "not_found"
    if status == 408:
        return "timeout"
    if status == 429:
        return "rate_limited"
    if 400 <= status < 500:
        return "bad_request"
    if status >= 500:
        return "server_error"
    return "http_error"


def _retryable_status(status: int) -> bool:
    return status in {408, 425, 429} or status >= 500


def _looks_like_timeout(exc: Exception) -> bool:
    """urllib3/requests 有时把读超时包成 ConnectionError/ChunkedEncodingError。"""
    text = str(exc).lower()
    return "timed out" in text or "timeout" in text


def _retry_after_s(resp: requests.Response) -> float | None:
    raw = resp.headers.get("Retry-After")
    if not raw:
        return None
    try:
        return max(0.0, float(raw))
    except ValueError:
        pass
    try:
        when = parsedate_to_datetime(raw)
        if when.tzinfo is None:
            when = when.replace(tzinfo=timezone.utc)
        return max(0.0, (when - datetime.now(timezone.utc)).total_seconds())
    except (TypeError, ValueError):
        return None


def _error_from_response(resp: requests.Response) -> tuple[str, str]:
    code = _code_for_status(resp.status_code)
    message = resp.text[:200]
    try:
        body = resp.json()
    except ValueError:
        return code, message
    if isinstance(body, dict):
        error = body.get("error")
        if isinstance(error, dict):
            server_code = str(error.get("code", ""))
            # 只接受客户端认识的分类；服务端自定义码（如 invalid_api_key）不进 code，
            # 否则 user_hint 与重试策略都会落空，把可读的 auth 变成兜底文案。
            if server_code in known_codes():
                code = server_code
            message = str(error.get("message", message))
    return code, message


def _backoff_s(
    attempt: int,
    base_s: float,
    retry_after_s: float | None,
    rng: random.Random | None,
) -> float:
    """第 attempt 次失败后要等多久；服务端给了 Retry-After 就优先用它。"""
    if retry_after_s is not None:
        return min(max(retry_after_s, 0.0), RETRY_AFTER_CAP_S)
    raw = base_s * (2 ** (attempt - 1))
    if raw <= 0:
        return 0.0
    generator = rng or random.Random()
    # full jitter：在 [0, raw] 里随机，避免多个客户端同时重试把服务端再打满。
    return min(generator.uniform(0.0, raw), RETRY_WAIT_CAP_S)


def chat(
    messages: list[dict[str, str]],
    temperature: float = 0.0,
    max_tokens: int | None = None,
) -> ChatResult:
    """一次非流式调用；第 25 章的整段返回路径，也是流式不可用时的降级路径。"""
    payload = _payload(messages, temperature, max_tokens, stream=False)
    log_event(
        logger,
        "chat.request",
        attempt=1,
        stream=False,
        model=config.chat_model(),
        host=_host(),
    )
    started = time.perf_counter()
    try:
        with requests.post(
            f"{config.chat_base()}/v1/chat/completions",
            json=payload,
            headers=_headers(),
            timeout=(CONNECT_TIMEOUT_S, config.timeout_s()),
        ) as resp:
            if resp.status_code >= 400:
                code, message = _error_from_response(resp)
                retryable = _retryable_status(resp.status_code)
                log_event(
                    logger,
                    "chat.error",
                    logging.WARNING,
                    status=resp.status_code,
                    code=code,
                    retryable=retryable,
                    stage="headers",
                    stream=False,
                )
                raise ChatError(
                    resp.status_code,
                    code,
                    message,
                    retryable=retryable,
                    stage="headers",
                    retry_after_s=_retry_after_s(resp) if resp.status_code == 429 else None,
                )

            try:
                body: dict[str, Any] = resp.json()
            except ValueError as exc:
                log_event(
                    logger,
                    "chat.error",
                    logging.WARNING,
                    status=resp.status_code,
                    code="not_json",
                    retryable=False,
                    stage="headers",
                    stream=False,
                )
                raise ChatError(
                    resp.status_code,
                    "not_json",
                    "响应不是 JSON",
                    retryable=False,
                    stage="headers",
                ) from exc

            try:
                text = body["choices"][0]["message"]["content"]
            except (KeyError, IndexError, TypeError) as exc:
                log_event(
                    logger,
                    "chat.error",
                    logging.WARNING,
                    status=resp.status_code,
                    code="bad_shape",
                    retryable=False,
                    stage="headers",
                    stream=False,
                )
                raise ChatError(
                    resp.status_code,
                    "bad_shape",
                    "响应缺少 choices[0].message.content",
                    retryable=False,
                    stage="headers",
                ) from exc

            if not isinstance(text, str) or not text.strip():
                log_event(
                    logger,
                    "chat.error",
                    logging.WARNING,
                    status=resp.status_code,
                    code="bad_shape",
                    retryable=False,
                    stage="headers",
                    stream=False,
                )
                raise ChatError(
                    resp.status_code,
                    "bad_shape",
                    "choices[0].message.content 不是非空字符串",
                    retryable=False,
                    stage="headers",
                )

            usage = body.get("usage", {})
            prompt_tokens = int(usage.get("prompt_tokens", 0))
            completion_tokens = int(usage.get("completion_tokens", 0))
            log_event(
                logger,
                "chat.response",
                status=resp.status_code,
                stream=False,
                latency_ms=int((time.perf_counter() - started) * 1000),
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
            )
            return ChatResult(
                text=str(text),
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                raw=body,
            )
    except requests.Timeout as exc:
        log_event(
            logger,
            "chat.error",
            logging.WARNING,
            status=0,
            code="timeout",
            retryable=True,
            stage="request",
            stream=False,
        )
        raise ChatError(
            0, "timeout", f"连接或读取超时：{exc}", retryable=True, stage="request"
        ) from exc
    except requests.ConnectionError as exc:
        log_event(
            logger,
            "chat.error",
            logging.WARNING,
            status=0,
            code="connection_error",
            retryable=True,
            stage="request",
            stream=False,
        )
        raise ChatError(
            0, "connection_error", f"连接失败：{exc}", retryable=True, stage="request"
        ) from exc
    except requests.RequestException as exc:
        log_event(
            logger,
            "chat.error",
            logging.WARNING,
            status=0,
            code="request_error",
            retryable=False,
            stage="request",
            stream=False,
        )
        raise ChatError(
            0, "request_error", f"请求失败：{exc}", retryable=False, stage="request"
        ) from exc


def chat_stream(
    messages: list[dict[str, str]],
    temperature: float = 0.0,
    max_tokens: int | None = None,
    on_retry: RetryCallback | None = None,
    rng: random.Random | None = None,
    sleep_fn: SleepFn | None = None,
) -> Iterator[str]:
    """流式调用，逐段产出 assistant 文本。

    只在一段文本都还没产出时自动重试；一旦页面已经显示了内容，
    再重试会产生重复文本，所以交给用户手动重试。
    """
    sleep = sleep_fn or time.sleep
    attempts = max(1, config.retry_max() + 1)
    last_error: ChatError | None = None

    for attempt in range(1, attempts + 1):
        try:
            yield from _stream_once(
                messages,
                temperature=temperature,
                max_tokens=max_tokens,
                attempt=attempt,
            )
            return
        except ChatError as exc:
            last_error = exc
            if not exc.retryable or attempt >= attempts:
                raise
            wait_s = _backoff_s(attempt, config.retry_base_s(), exc.retry_after_s, rng)
            log_event(
                logger,
                "chat.retry",
                logging.WARNING,
                attempt=attempt,
                code=exc.code,
                status=exc.status,
                retryable=True,
                wait_ms=int(wait_s * 1000),
            )
            if on_retry is not None:
                on_retry(attempt, exc, wait_s)
            sleep(wait_s)

    if last_error is not None:
        raise last_error


def _stream_once(
    messages: list[dict[str, str]],
    *,
    temperature: float,
    max_tokens: int | None,
    attempt: int,
) -> Iterator[str]:
    payload = _payload(messages, temperature, max_tokens, stream=True)
    log_event(
        logger,
        "chat.request",
        attempt=attempt,
        stream=True,
        model=config.chat_model(),
        host=_host(),
    )
    started = time.perf_counter()

    try:
        resp = requests.post(
            f"{config.chat_base()}/v1/chat/completions",
            json=payload,
            headers=_headers(),
            timeout=(CONNECT_TIMEOUT_S, config.timeout_s()),
            stream=True,
        )
    except requests.Timeout as exc:
        log_event(
            logger,
            "chat.error",
            logging.WARNING,
            status=0,
            code="timeout",
            retryable=True,
            stage="request",
            stream=True,
        )
        raise ChatError(
            0, "timeout", f"连接或读取超时：{exc}", retryable=True, stage="request"
        ) from exc
    except requests.ConnectionError as exc:
        log_event(
            logger,
            "chat.error",
            logging.WARNING,
            status=0,
            code="connection_error",
            retryable=True,
            stage="request",
            stream=True,
        )
        raise ChatError(
            0, "connection_error", f"连接失败：{exc}", retryable=True, stage="request"
        ) from exc
    except requests.RequestException as exc:
        log_event(
            logger,
            "chat.error",
            logging.WARNING,
            status=0,
            code="request_error",
            retryable=False,
            stage="request",
            stream=True,
        )
        raise ChatError(
            0, "request_error", f"请求失败：{exc}", retryable=False, stage="request"
        ) from exc

    with resp:
        if resp.status_code >= 400:
            code, message = _error_from_response(resp)
            retryable = _retryable_status(resp.status_code)
            log_event(
                logger,
                "chat.error",
                logging.WARNING,
                status=resp.status_code,
                code=code,
                retryable=retryable,
                stage="headers",
                stream=True,
            )
            raise ChatError(
                resp.status_code,
                code,
                message,
                retryable=retryable,
                stage="headers",
                retry_after_s=_retry_after_s(resp) if resp.status_code == 429 else None,
            )

        content_type = resp.headers.get("Content-Type", "")
        if not content_type.startswith("text/event-stream"):
            log_event(
                logger,
                "chat.error",
                logging.WARNING,
                status=resp.status_code,
                code="not_sse",
                retryable=False,
                stage="headers",
                stream=True,
            )
            raise ChatError(
                resp.status_code,
                "not_sse",
                f"Content-Type={content_type!r}",
                retryable=False,
                stage="headers",
            )

        chars = 0
        ttft_ms: int | None = None
        done = False
        saw_finish = False
        truncated = False
        filtered = False
        data_lines: list[str] = []

        def bad_shape(message: str) -> ChatError:
            log_event(
                logger,
                "chat.error",
                logging.WARNING,
                status=resp.status_code,
                code="bad_shape",
                retryable=False,
                stage="stream",
                stream=True,
                chars_received=chars,
                stream_completed=False,
            )
            return ChatError(
                resp.status_code,
                "bad_shape",
                message,
                retryable=False,
                stage="stream",
            )

        # SSE 按规范使用 UTF-8；部分 OpenAI 兼容端点不写 charset，requests 会按
        # ISO-8859-1 解码，导致中文流式内容变成乱码。
        resp.encoding = "utf-8"
        try:
            for raw in resp.iter_lines(decode_unicode=True):
                line = raw or ""
                if line == "":
                    if not data_lines:
                        continue
                    data = "\n".join(data_lines)
                    data_lines = []
                    if data.strip() == "[DONE]":
                        done = True
                        break
                    try:
                        event = json.loads(data)
                    except json.JSONDecodeError as exc:
                        raise bad_shape("流事件不是 JSON") from exc
                    if not isinstance(event, dict):
                        raise bad_shape("流事件不是对象")
                    if "error" in event:
                        error = event.get("error")
                        if isinstance(error, dict):
                            code = str(error.get("code", "stream_error"))
                            message = str(error.get("message", ""))
                        else:
                            code = "stream_error"
                            message = "流事件返回 error"
                        log_event(
                            logger,
                            "chat.error",
                            logging.WARNING,
                            status=resp.status_code,
                            code=code,
                            retryable=False,
                            stage="stream",
                            stream=True,
                            chars_received=chars,
                            stream_completed=False,
                        )
                        raise ChatError(
                            resp.status_code, code, message, retryable=False, stage="stream"
                        )
                    choices = event.get("choices")
                    if choices is None:
                        raise bad_shape("流事件缺少 choices")
                    if not isinstance(choices, list):
                        raise bad_shape("choices 不是数组")
                    if not choices:  # usage chunk 可能没有 choices
                        continue
                    choice = choices[0]
                    if not isinstance(choice, dict):
                        raise bad_shape("choices[0] 不是对象")
                    finish_reason = choice.get("finish_reason")
                    if finish_reason == "length":
                        truncated = True
                    elif finish_reason == "content_filter":
                        filtered = True
                    elif finish_reason is not None:
                        saw_finish = True
                    delta = choice.get("delta") or {}
                    if not isinstance(delta, dict):
                        raise bad_shape("delta 不是对象")
                    content = delta.get("content")
                    if content is None or content == "":
                        continue
                    if not isinstance(content, str):
                        raise bad_shape("delta.content 不是字符串")
                    if ttft_ms is None:
                        ttft_ms = int((time.perf_counter() - started) * 1000)
                    chars += len(content)
                    yield content
                elif line.startswith(":"):
                    continue
                else:
                    field, _, value = line.partition(":")
                    if field == "data":
                        data_lines.append(value[1:] if value.startswith(" ") else value)
        except requests.Timeout as exc:
            log_event(
                logger,
                "chat.error",
                logging.WARNING,
                status=resp.status_code,
                code="timeout",
                retryable=chars == 0,
                stage="stream",
                stream=True,
                chars_received=chars,
                stream_completed=False,
            )
            raise ChatError(
                resp.status_code,
                "timeout",
                f"流读取超时：{exc}",
                retryable=chars == 0,
                stage="stream",
            ) from exc
        except requests.RequestException as exc:
            if _looks_like_timeout(exc):
                log_event(
                    logger,
                    "chat.error",
                    logging.WARNING,
                    status=resp.status_code,
                    code="timeout",
                    retryable=chars == 0,
                    stage="stream",
                    stream=True,
                    chars_received=chars,
                    stream_completed=False,
                )
                raise ChatError(
                    resp.status_code,
                    "timeout",
                    f"流读取超时：{exc}",
                    retryable=chars == 0,
                    stage="stream",
                ) from exc
            log_event(
                logger,
                "stream_incomplete",
                logging.WARNING,
                status=resp.status_code,
                code="stream_cut",
                retryable=chars == 0,
                stage="stream",
                stream=True,
                chars_received=chars,
                stream_completed=False,
            )
            raise ChatError(
                resp.status_code,
                "stream_cut",
                f"流中断：{exc}",
                retryable=chars == 0,
                stage="stream",
            ) from exc

    if truncated:
        log_event(
            logger,
            "stream_incomplete",
            logging.WARNING,
            status=resp.status_code,
            code="truncated",
            retryable=False,
            stage="stream",
            stream=True,
            chars_received=chars,
            stream_completed=False,
        )
        raise ChatError(
            resp.status_code,
            "truncated",
            "finish_reason=length，输出被 max_tokens 截断",
            retryable=False,
            stage="stream",
        )

    if filtered:
        log_event(
            logger,
            "stream_filtered",
            logging.WARNING,
            status=resp.status_code,
            code="filtered",
            retryable=False,
            stage="stream",
            stream=True,
            chars_received=chars,
            stream_completed=False,
        )
        raise ChatError(
            resp.status_code,
            "filtered",
            "finish_reason=content_filter，输出被内容策略拦截",
            retryable=False,
            stage="stream",
        )

    if not done and not saw_finish:
        log_event(
            logger,
            "stream_incomplete",
            logging.WARNING,
            status=resp.status_code,
            code="stream_cut",
            retryable=chars == 0,
            stage="stream",
            stream=True,
            chars_received=chars,
            stream_completed=False,
        )
        raise ChatError(
            resp.status_code,
            "stream_cut",
            f"未收到结束标记，已收到 {chars} 字",
            retryable=chars == 0,
            stage="stream",
        )

    log_event(
        logger,
        "chat.response",
        status=resp.status_code,
        stream=True,
        latency_ms=int((time.perf_counter() - started) * 1000),
        ttft_ms=ttft_ms or 0,
        chars_received=chars,
        stream_completed=True,
    )
