"""A5 认证：PBKDF2 密码校验、Session 存储、HS256 JWT 与当前主体依赖。

口径：L1/L2 本地教学实现，不是生产级认证系统；认证签名密钥只从环境变量读取；
token、Cookie、密码不进日志、错误响应或 URL。
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
import uuid
from typing import Any

import jwt
from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from errors import AppError

SESSION_COOKIE = "a05_session"
JWT_ALGORITHM = "HS256"
_bearer_scheme = HTTPBearer(
    auto_error=False,
    description="Bearer JWT（教学本地 HS256）；也支持 HttpOnly Session Cookie（a05_session）",
)


def hash_password(password: str, salt: str, iterations: int) -> str:
    derived = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        int(iterations),
        32,
    )
    return derived.hex()


def verify_password(password: str, account: dict[str, Any], iterations: int) -> bool:
    expected = str(account.get("password_hash", ""))
    if not expected:
        return False
    actual = hash_password(password, str(account.get("salt", "")), iterations)
    return hmac.compare_digest(actual, expected)


def find_account(config: dict[str, Any], username: str) -> dict[str, Any] | None:
    for account in config.get("accounts", []):
        if account.get("username") == username:
            return account
    return None


def authenticate_account(config: dict[str, Any], username: str, password: str) -> dict[str, Any]:
    account = find_account(config, username)
    iterations = int(config.get("pbkdf2_iterations", 4096))
    if account is None or not verify_password(password, account, iterations):
        raise AppError(401, "invalid_credentials", "用户名或密码错误")
    return account


class SessionStore:
    """服务端内存会话：单进程、重启丢失、多实例不共享（教学简化）。"""

    def __init__(self) -> None:
        self._sessions: dict[str, dict[str, Any]] = {}

    def create(self, account: dict[str, Any], now: float, ttl_seconds: int) -> str:
        session_id = secrets.token_urlsafe(32)
        self._sessions[session_id] = {
            "username": str(account["username"]),
            "role": str(account["role"]),
            "tenant_id": str(account["tenant_id"]),
            "expires_at": float(now) + float(ttl_seconds),
        }
        return session_id

    def get(self, session_id: str, now: float) -> dict[str, Any] | None:
        record = self._sessions.get(session_id)
        if record is None:
            return None
        if float(now) >= record["expires_at"]:
            self._sessions.pop(session_id, None)
            return None
        return dict(record)

    def delete(self, session_id: str) -> None:
        self._sessions.pop(session_id, None)


def issue_jwt(account: dict[str, Any], secret: str, ttl_seconds: int, now: float) -> str:
    issued_at = int(now)
    payload = {
        "sub": str(account["username"]),
        "role": str(account["role"]),
        "tenant": str(account["tenant_id"]),
        "iat": issued_at,
        "exp": issued_at + int(ttl_seconds),
        "jti": uuid.uuid4().hex,
    }
    return jwt.encode(payload, secret, algorithm=JWT_ALGORITHM)


def verify_jwt(token: str, secret: str, now: float) -> dict[str, Any]:
    try:
        payload = jwt.decode(
            token,
            secret,
            algorithms=[JWT_ALGORITHM],
            options={"verify_exp": False, "verify_iat": False, "verify_nbf": False},
        )
    except jwt.PyJWTError as exc:
        raise AppError(
            401,
            "invalid_token",
            "令牌无效或已过期",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
    if not isinstance(payload, dict):
        raise AppError(401, "invalid_token", "令牌载荷无效", headers={"WWW-Authenticate": "Bearer"})
    required = ("sub", "role", "tenant", "iat", "exp")
    if any(key not in payload for key in required):
        raise AppError(
            401, "invalid_token", "令牌缺少必要声明", headers={"WWW-Authenticate": "Bearer"}
        )
    for key in ("sub", "role", "tenant"):
        if not isinstance(payload[key], str) or not payload[key]:
            raise AppError(
                401, "invalid_token", "令牌声明无效", headers={"WWW-Authenticate": "Bearer"}
            )
    exp = payload.get("exp")
    iat = payload.get("iat")
    if not isinstance(exp, int) or not isinstance(iat, int):
        raise AppError(
            401, "invalid_token", "令牌时间声明无效", headers={"WWW-Authenticate": "Bearer"}
        )
    if float(now) >= float(exp):
        raise AppError(401, "invalid_token", "令牌已过期", headers={"WWW-Authenticate": "Bearer"})
    return payload


def _principal_from_account(account: dict[str, Any], auth_method: str) -> dict[str, Any]:
    return {
        "username": str(account["username"]),
        "role": str(account["role"]),
        "tenant_id": str(account["tenant_id"]),
        "auth_method": auth_method,
    }


def get_current_principal(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
) -> dict[str, Any]:
    """取当前主体：Bearer JWT 优先，其次 HttpOnly Session Cookie；都没有返回 401。"""
    state = request.app.state.a05
    config = state.config
    principal: dict[str, Any] | None = None
    if credentials is not None:
        if str(getattr(credentials, "scheme", "")).lower() != "bearer":
            raise AppError(
                401,
                "unauthenticated",
                "Authorization 头必须使用 Bearer <token>",
                headers={"WWW-Authenticate": "Bearer"},
            )
        payload = verify_jwt(credentials.credentials, state.auth_secret, state.clock.now())
        account = find_account(config, str(payload["sub"]))
        if (
            account is None
            or account["role"] != payload["role"]
            or account["tenant_id"] != payload["tenant"]
        ):
            raise AppError(
                401, "invalid_token", "令牌对应的账号无效", headers={"WWW-Authenticate": "Bearer"}
            )
        principal = _principal_from_account(account, "jwt")
    elif "authorization" in request.headers:
        raise AppError(
            401,
            "unauthenticated",
            "Authorization 头必须使用 Bearer <token>",
            headers={"WWW-Authenticate": "Bearer"},
        )
    else:
        session_id = request.cookies.get(SESSION_COOKIE)
        if not session_id:
            raise AppError(
                401,
                "unauthenticated",
                "缺少认证凭证",
                headers={"WWW-Authenticate": "Bearer"},
            )
        record = state.sessions.get(session_id, state.clock.now())
        if record is None:
            raise AppError(
                401, "invalid_token", "会话无效或已过期", headers={"WWW-Authenticate": "Bearer"}
            )
        account = find_account(config, record["username"])
        if (
            account is None
            or account["role"] != record["role"]
            or account["tenant_id"] != record["tenant_id"]
        ):
            raise AppError(
                401, "invalid_token", "会话对应的账号无效", headers={"WWW-Authenticate": "Bearer"}
            )
        principal = _principal_from_account(account, "session")
    request.state.user_id = principal["username"]
    request.state.tenant_id = principal["tenant_id"]
    request.state.role = principal["role"]
    request.state.auth_method = principal["auth_method"]
    return principal
