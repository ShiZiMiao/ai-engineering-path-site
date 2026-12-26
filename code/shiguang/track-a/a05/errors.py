"""A5 统一错误信封与异常处理器。

响应形状：{"error": {"code": "...", "message": "...", "request_id": "...", "details": [...]?}}
绝不把 traceback、密钥、Cookie、token 或敏感原文写进响应体。
"""

from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from schemas import ErrorDetail, ErrorResponse, ValidationDetail

error_logger = logging.getLogger("a05.error")


class AppError(Exception):
    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        details: list[ValidationDetail] | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = int(status_code)
        self.code = code
        self.message = message
        self.details = details
        self.headers = headers or {}


def get_request_id(request: Request) -> str:
    value = getattr(request.state, "request_id", None)
    return str(value) if value else "unavailable"


def build_error_response(
    status_code: int,
    code: str,
    message: str,
    request_id: str,
    details: list[ValidationDetail] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    payload = ErrorResponse(
        error=ErrorDetail(code=code, message=message, request_id=request_id, details=details)
    )
    merged_headers: dict[str, str] = {"X-Request-ID": request_id}
    if headers:
        merged_headers.update(headers)
    return JSONResponse(
        status_code=status_code,
        content=payload.model_dump(exclude_none=True),
        headers=merged_headers,
    )


async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    request.state.error_code = exc.code
    return build_error_response(
        exc.status_code,
        exc.code,
        exc.message,
        get_request_id(request),
        exc.details,
        exc.headers,
    )


async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    request.state.error_code = "validation_error"
    details = [
        ValidationDetail(
            loc=".".join(str(part) for part in err.get("loc", ())),
            msg=str(err.get("msg", "")),
            type=str(err.get("type", "")),
        )
        for err in exc.errors()
    ]
    return build_error_response(
        422,
        "validation_error",
        "请求参数校验失败",
        get_request_id(request),
        details,
    )


async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    mapping: dict[int, tuple[str, str]] = {
        401: ("unauthenticated", "需要认证"),
        403: ("forbidden", "无权执行该操作"),
        404: ("not_found", "资源不存在"),
        405: ("method_not_allowed", "请求方法不允许"),
    }
    code, message = mapping.get(exc.status_code, ("http_error", "请求失败"))
    request.state.error_code = code
    headers = dict(exc.headers) if exc.headers else None
    return build_error_response(
        exc.status_code, code, message, get_request_id(request), headers=headers
    )


async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    request.state.error_code = "internal_error"
    error_logger.error(
        "unhandled_exception request_id=%s exc_type=%s",
        get_request_id(request),
        type(exc).__name__,
        exc_info=True,
    )
    return build_error_response(
        500,
        "internal_error",
        "服务器内部错误",
        get_request_id(request),
    )


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, app_error_handler)  # type: ignore[arg-type]
    app.add_exception_handler(RequestValidationError, validation_exception_handler)  # type: ignore[arg-type]
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)  # type: ignore[arg-type]
    app.add_exception_handler(Exception, unhandled_exception_handler)  # type: ignore[arg-type]
