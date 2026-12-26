"""A5 Request ID 中间件与 JSON 结构化日志。

- 校验/生成 X-Request-ID，放进 scope["state"]，并在响应头回写（包括错误响应）；
- 记录 event / request_id / user_id / tenant_id / role / method / route / status /
  latency_ms / error_code；
- route 用路由模板（如 /api/v1/items/{item_id}），不记录原始路径/查询串；
- 不记录 Authorization、Cookie、token、密码、请求体原文或原始 PII；
- 未捕获异常在中间件里转成统一 500 信封（带 request_id），日志里才记异常类型与堆栈。
"""

from __future__ import annotations

import json
import logging
import re
import uuid
from typing import Any

from starlette.types import ASGIApp, Message, Receive, Scope, Send

from config import Clock
from errors import build_error_response

REQUEST_ID_PATTERN = re.compile(r"^[A-Za-z0-9._-]{8,64}$")
access_logger = logging.getLogger("a05.access")
error_logger = logging.getLogger("a05.error")


def _request_id_from_scope(scope: Scope) -> str:
    for key, value in scope.get("headers", []):
        if key.lower() == b"x-request-id":
            try:
                candidate = value.decode("latin-1")
            except UnicodeDecodeError:
                return uuid.uuid4().hex
            if REQUEST_ID_PATTERN.fullmatch(candidate):
                return candidate
            return uuid.uuid4().hex
    return uuid.uuid4().hex


def _route_template(scope: Scope) -> str:
    route = scope.get("route")
    path = getattr(route, "path", None)
    if isinstance(path, str) and path:
        return path
    return "<unmatched>"


class RequestContextMiddleware:
    def __init__(self, app: ASGIApp, clock: Clock) -> None:
        self.app = app
        self.clock = clock

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        request_id = _request_id_from_scope(scope)
        state = scope.setdefault("state", {})
        if not isinstance(state, dict):
            state = {}
            scope["state"] = state
        state["request_id"] = request_id
        state.setdefault("user_id", None)
        state.setdefault("tenant_id", None)
        state.setdefault("role", None)
        state["error_code"] = None
        started = self.clock.now()
        status_holder: dict[str, Any] = {"status": None, "started": False}

        async def send_wrapper(message: Message) -> None:
            if message["type"] == "http.response.start":
                status_holder["status"] = message["status"]
                status_holder["started"] = True
                headers = [
                    (key, value)
                    for key, value in message.get("headers", [])
                    if key.lower() != b"x-request-id"
                ]
                headers.append((b"x-request-id", request_id.encode("ascii")))
                message = {**message, "headers": headers}
            await send(message)

        try:
            await self.app(scope, receive, send_wrapper)
        except Exception as exc:
            if status_holder["started"]:
                raise
            state["error_code"] = "internal_error"
            error_logger.error(
                "unhandled_exception request_id=%s exc_type=%s",
                request_id,
                type(exc).__name__,
                exc_info=True,
            )
            response = build_error_response(500, "internal_error", "服务器内部错误", request_id)
            await response(scope, receive, send_wrapper)
            self._log(scope, request_id, 500, started)
        else:
            self._log(scope, request_id, int(status_holder["status"] or 500), started)

    def _log(self, scope: Scope, request_id: str, status: int, started: float) -> None:
        state = scope.get("state", {})
        if not isinstance(state, dict):
            state = {}
        latency_ms = round((self.clock.now() - started) * 1000, 3)
        record = {
            "event": "http.request",
            "request_id": request_id,
            "user_id": state.get("user_id"),
            "tenant_id": state.get("tenant_id"),
            "role": state.get("role"),
            "method": scope.get("method"),
            "route": _route_template(scope),
            "status": status,
            "latency_ms": latency_ms,
            "error_code": state.get("error_code"),
        }
        access_logger.info(json.dumps(record, ensure_ascii=False, sort_keys=True))
