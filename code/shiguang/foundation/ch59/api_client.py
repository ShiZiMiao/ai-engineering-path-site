"""第 23 章同步客户端：requests + 统一超时 + 状态码分支 + SSE 读取。"""

from __future__ import annotations

import json
from typing import Any, Iterator

import requests

from config import api_base, api_key

TIMEOUT = (3.05, 10.0)  # (连接超时, 读取超时)，单位秒
STREAM_TIMEOUT = (3.05, 30.0)


class ApiError(Exception):
    """把错误信封翻成一个可分支的异常。"""

    def __init__(self, status: int, code: str, message: str) -> None:
        super().__init__(f"{status} {code}: {message}")
        self.status = status
        self.code = code
        self.message = message


def action_for(status: int) -> str:
    """状态码 -> 下一步动作。0 表示还没到 HTTP 层。"""
    if status == 0:
        return "先看配置与网络，不是 HTTP 层"
    if status == 400:
        return "改请求，不重试"
    if status == 401:
        return "补/换 key，不重试"
    if status == 403:
        return "找权限，不重试"
    if status == 404:
        return "核对 id/路径"
    if status == 409:
        return "读当前状态再决定"
    if status == 429:
        return "按 Retry-After 退避"
    if status >= 500:
        return "可退避重试；仍失败报障"
    return "看契约再决定"


def _error_from(resp: requests.Response) -> ApiError:
    try:
        payload = resp.json()
    except ValueError:
        return ApiError(resp.status_code, "not_json", resp.text[:120])
    error = payload.get("error", {}) if isinstance(payload, dict) else {}
    return ApiError(
        resp.status_code,
        str(error.get("code", "unknown")),
        str(error.get("message", "")),
    )


def _check(resp: requests.Response) -> dict[str, Any]:
    if resp.status_code >= 400:
        raise _error_from(resp)
    content_type = resp.headers.get("Content-Type", "")
    if not content_type.startswith("application/json"):
        raise ApiError(resp.status_code, "not_json", f"Content-Type={content_type!r}")
    return resp.json()


def list_items(
    category: str | None = None,
    max_price_yuan: int | None = None,
    limit: int = 20,
    offset: int = 0,
) -> dict[str, Any]:
    params: dict[str, Any] = {"limit": limit, "offset": offset}
    if category:
        params["category"] = category
    if max_price_yuan is not None:
        params["max_price_yuan"] = max_price_yuan
    resp = requests.get(f"{api_base()}/api/items", params=params, timeout=TIMEOUT)
    return _check(resp)


def get_item_with_meta(item_id: str) -> tuple[dict[str, Any], int, str]:
    resp = requests.get(f"{api_base()}/api/items/{item_id}", timeout=TIMEOUT)
    return _check(resp), resp.status_code, resp.headers.get("Content-Type", "")


def get_item(item_id: str) -> dict[str, Any]:
    item, _, _ = get_item_with_meta(item_id)
    return item


def preview_order_with_meta(
    item_id: str,
    quantity: int,
    key: str | None = None,
) -> tuple[dict[str, Any], int]:
    if key is None:
        key = api_key()
        if not key:
            raise ApiError(0, "missing_key", "缺少 SHIGUANG_API_KEY：复制 .env.example 为 .env")
    headers = {"Authorization": f"Bearer {key}"} if key else {}
    body = {"item_id": item_id, "quantity": quantity}
    resp = requests.post(
        f"{api_base()}/api/orders/preview",
        json=body,
        headers=headers,
        timeout=TIMEOUT,
    )
    return _check(resp), resp.status_code


def preview_order(
    item_id: str,
    quantity: int,
    key: str | None = None,
) -> dict[str, Any]:
    result, _ = preview_order_with_meta(item_id, quantity, key)
    return result


def get_lab_status(code: int) -> None:
    resp = requests.get(f"{api_base()}/lab/status/{code}", timeout=TIMEOUT)
    _check(resp)


def get_lab_slow_with_meta(
    seconds: float = 3.0,
    timeout: float = 10.0,
) -> tuple[dict[str, Any], int]:
    resp = requests.get(
        f"{api_base()}/lab/slow",
        params={"seconds": seconds},
        timeout=(3.05, timeout),
    )
    return _check(resp), resp.status_code


def get_lab_slow(seconds: float = 3.0, timeout: float = 10.0) -> dict[str, Any]:
    result, _ = get_lab_slow_with_meta(seconds, timeout)
    return result


def _iter_sse_events(resp: requests.Response) -> Iterator[str]:
    content_type = resp.headers.get("Content-Type", "")
    if not content_type.startswith("text/event-stream"):
        raise ApiError(resp.status_code, "not_sse", f"Content-Type={content_type!r}")
    data_lines: list[str] = []
    for raw in resp.iter_lines(decode_unicode=True):
        line = raw or ""
        if line == "":  # 空行：一条事件结束，多条 data 拼成一条消息
            if data_lines:
                yield "\n".join(data_lines)
                data_lines = []
            continue
        if line.startswith(":"):  # 注释/keep-alive
            continue
        field, _, value = line.partition(":")
        if field != "data":
            continue
        data_lines.append(value[1:] if value.startswith(" ") else value)
    # EOF 时仍未遇到空行的半条事件，按 SSE 规范丢弃


def stream_echo(text: str) -> Iterator[dict[str, Any] | str]:
    url = f"{api_base()}/lab/stream"
    with requests.get(
        url,
        params={"text": text},
        stream=True,
        timeout=STREAM_TIMEOUT,
    ) as resp:
        if resp.status_code >= 400:
            raise _error_from(resp)
        for payload in _iter_sse_events(resp):
            if payload == "[DONE]":
                yield payload
                return
            yield json.loads(payload)
