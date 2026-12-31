"""A5 Pydantic v2 模型：请求/响应/错误/主体/任务/回调。

所有请求模型使用 extra="forbid"：请求体出现 tenant_id 等未允许字段返回 422。
"""

from __future__ import annotations

from typing import Any
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field, field_validator


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class ItemOut(StrictModel):
    item_id: str
    title: str
    price: str
    condition: str
    category: str
    price_yuan: int | None


class ConsultationRequest(StrictModel):
    item_id: str = Field(pattern=r"^SP\d{3}$")
    question: str = Field(min_length=1, max_length=200)


class ConsultationResponse(StrictModel):
    item_id: str
    answer: str
    stub: bool = True


class TokenRequest(StrictModel):
    username: str = Field(min_length=3, max_length=32, pattern=r"^[a-z0-9_]+$")
    password: str = Field(min_length=1, max_length=200)


class SessionRequest(StrictModel):
    username: str = Field(min_length=3, max_length=32, pattern=r"^[a-z0-9_]+$")
    password: str = Field(min_length=1, max_length=200)


class TokenResponse(StrictModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    username: str
    role: str
    tenant_id: str


class SessionResponse(StrictModel):
    username: str
    role: str
    tenant_id: str
    expires_in: int


class LogoutResponse(StrictModel):
    ok: bool = True


class Principal(StrictModel):
    username: str
    role: str
    tenant_id: str
    auth_method: str


class EscalationRequest(StrictModel):
    item_id: str = Field(pattern=r"^SP\d{3}$")
    reason: str = Field(min_length=1, max_length=200)
    callback_url: str | None = None

    @field_validator("callback_url")
    @classmethod
    def _loopback_only(cls, value: str | None) -> str | None:
        if value is None:
            return None
        parsed = urlsplit(value)
        if parsed.scheme not in ("http", "https"):
            raise ValueError("callback_url 必须使用 http 或 https")
        if parsed.username is not None or parsed.password is not None:
            raise ValueError("callback_url 不允许包含用户信息")
        try:
            port = parsed.port
        except ValueError as exc:
            raise ValueError("callback_url 端口无效") from exc
        if parsed.hostname not in ("127.0.0.1", "localhost") or port is None:
            raise ValueError(
                "callback_url 仅允许本地回环地址 http/https（如 http://127.0.0.1:9999/webhook）"
            )
        return value


class JobAccepted(StrictModel):
    job_id: str
    status: str
    location: str
    replayed: bool = False


class JobOut(StrictModel):
    job_id: str
    status: str
    attempts: int
    item_id: str
    result: dict[str, Any] | None = None
    error_code: str | None = None
    webhook_status: str | None = None
    created_at: int
    updated_at: int


class ValidationDetail(StrictModel):
    loc: str
    msg: str
    type: str


class ErrorDetail(StrictModel):
    code: str
    message: str
    request_id: str
    details: list[ValidationDetail] | None = None


class ErrorResponse(StrictModel):
    error: ErrorDetail
