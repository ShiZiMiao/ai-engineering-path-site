"""A5 FastAPI 应用：路由、认证/授权、限流、错误处理、中间件、异步任务与 SSE。

教学服务，只在本机回环使用；/docs、/redoc 默认关闭（docs_url=None、redoc_url=None），
离线看 /openapi.json 或 python main.py openapi；没有真实外部 API/DB/云/Docker。
"""

from __future__ import annotations

import dataclasses
from collections.abc import Callable
from typing import Any

import httpx
from fastapi import Depends, FastAPI, Header, Path, Request, Response
from fastapi.responses import StreamingResponse

from auth import (
    SESSION_COOKIE,
    SessionStore,
    authenticate_account,
    get_current_principal,
    issue_jwt,
)
from config import (
    Clock,
    ConfigError,
    load_config,
    load_env_file,
    resolve_secrets,
    validate_config,
)
from errors import AppError, register_exception_handlers
from jobs import JobManager
from middleware import RequestContextMiddleware
from rate_limit import RateLimiter, enforce_rate_limit
from rbac import require_permission
from schemas import (
    ConsultationRequest,
    ConsultationResponse,
    ErrorResponse,
    EscalationRequest,
    ItemOut,
    JobAccepted,
    JobOut,
    LogoutResponse,
    Principal,
    SessionRequest,
    SessionResponse,
    TokenRequest,
    TokenResponse,
)
from service import consult, get_item_payload, list_items
from webhook import WebhookReceiver, WebhookSender


@dataclasses.dataclass
class A05State:
    config: dict[str, Any]
    clock: Clock
    auth_secret: str
    webhook_secret: str
    sessions: SessionStore
    rate_limiter: RateLimiter
    jobs: JobManager
    webhook_receiver: WebhookReceiver


def create_app(
    config: dict[str, Any] | None = None,
    *,
    clock: Clock | None = None,
    webhook_transport: httpx.BaseTransport | None = None,
    sleep_fn: Callable[[float], None] | None = None,
    load_env: bool = True,
) -> FastAPI:
    cfg = config if config is not None else load_config()
    validate_config(cfg)
    if load_env:
        load_env_file()
    active_clock = clock if clock is not None else Clock()
    auth_value, webhook_value = resolve_secrets()
    if not cfg.get("accounts"):
        raise ConfigError("配置 accounts 不能为空")
    sender = WebhookSender(
        cfg,
        webhook_value,
        active_clock,
        transport=webhook_transport,
        sleep_fn=sleep_fn,
    )
    receiver = WebhookReceiver(
        webhook_value,
        active_clock,
        tolerance_seconds=float(cfg.get("webhook_tolerance_seconds", 300)),
    )
    state = A05State(
        config=cfg,
        clock=active_clock,
        auth_secret=auth_value,
        webhook_secret=webhook_value,
        sessions=SessionStore(),
        rate_limiter=RateLimiter(active_clock),
        jobs=JobManager(cfg, active_clock, sender, sleep_fn=sleep_fn),
        webhook_receiver=receiver,
    )
    app = FastAPI(
        title="拾光集市教学后端（A5）",
        description="A5 FastAPI 后端教学服务：教学桩，不是平台真实 API；离线看 /openapi.json。",
        version="0.1.0",
        docs_url=None,
        redoc_url=None,
    )
    app.state.a05 = state
    register_exception_handlers(app)

    # ---------------------------------------------------------------- 公共与认证
    @app.get("/healthz", summary="健康检查", tags=["meta"])
    def healthz() -> dict[str, str]:
        return {"status": "ok"}

    @app.post(
        "/api/v1/auth/token",
        response_model=TokenResponse,
        summary="本地 OAuth2 密码模式风格 token 端点（教学简化；密码模式仅教学演示，不是生产推荐）",
        description="本地 HS256 教学签发，请求体为 JSON（教学简化）；生产主流是授权码 + PKCE。",
        tags=["auth"],
    )
    def create_token(payload: TokenRequest) -> TokenResponse:
        account = authenticate_account(cfg, payload.username, payload.password)
        ttl = int(cfg.get("jwt_ttl_seconds", 900))
        token = issue_jwt(account, auth_value, ttl, active_clock.now())
        return TokenResponse(
            access_token=token,
            expires_in=ttl,
            username=str(account["username"]),
            role=str(account["role"]),
            tenant_id=str(account["tenant_id"]),
        )

    @app.post(
        "/api/v1/auth/session",
        response_model=SessionResponse,
        summary="登录并创建服务端 Session（HttpOnly Cookie）",
        tags=["auth"],
    )
    def create_session(payload: SessionRequest, response: Response) -> SessionResponse:
        account = authenticate_account(cfg, payload.username, payload.password)
        ttl = int(cfg.get("session_ttl_seconds", 1800))
        session_id = state.sessions.create(account, active_clock.now(), ttl)
        response.set_cookie(
            key=SESSION_COOKIE,
            value=session_id,
            max_age=ttl,
            httponly=True,
            samesite="lax",
            secure=False,
            path="/",
        )
        return SessionResponse(
            username=str(account["username"]),
            role=str(account["role"]),
            tenant_id=str(account["tenant_id"]),
            expires_in=ttl,
        )

    @app.post(
        "/api/v1/auth/logout",
        response_model=LogoutResponse,
        summary="登出并删除服务端 Session",
        tags=["auth"],
    )
    def logout(
        request: Request,
        response: Response,
        _principal: dict[str, Any] = Depends(get_current_principal),
    ) -> LogoutResponse:
        session_id = request.cookies.get(SESSION_COOKIE)
        if session_id:
            state.sessions.delete(session_id)
        response.delete_cookie(SESSION_COOKIE, path="/")
        return LogoutResponse()

    @app.get(
        "/api/v1/me",
        response_model=Principal,
        summary="查看当前认证主体（不含凭证）",
        tags=["auth"],
        dependencies=[Depends(require_permission("me:read")), Depends(enforce_rate_limit)],
        responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}},
    )
    def me(principal: dict[str, Any] = Depends(get_current_principal)) -> Principal:
        return Principal(**principal)

    # ---------------------------------------------------------------- 商品与咨询
    @app.get(
        "/api/v1/items",
        response_model=list[ItemOut],
        summary="列出 8 件教学商品（只读复用已登记事实）",
        tags=["items"],
        dependencies=[Depends(require_permission("items:read")), Depends(enforce_rate_limit)],
        responses={
            401: {"model": ErrorResponse},
            403: {"model": ErrorResponse},
            429: {"model": ErrorResponse},
        },
    )
    def get_items() -> list[ItemOut]:
        return [ItemOut(**payload) for payload in list_items()]

    @app.get(
        "/api/v1/items/{item_id}",
        response_model=ItemOut,
        summary="按 item_id 查询商品",
        tags=["items"],
        dependencies=[Depends(require_permission("items:read")), Depends(enforce_rate_limit)],
        responses={
            401: {"model": ErrorResponse},
            403: {"model": ErrorResponse},
            404: {"model": ErrorResponse},
            422: {"model": ErrorResponse},
            429: {"model": ErrorResponse},
        },
    )
    def get_item(item_id: str = Path(pattern=r"^SP\d{3}$")) -> ItemOut:
        return ItemOut(**get_item_payload(item_id))

    @app.post(
        "/api/v1/consultations",
        response_model=ConsultationResponse,
        summary="同步教学桩咨询端点（不是模型输出，不新增规则）",
        tags=["consult"],
        dependencies=[Depends(require_permission("consult:ask")), Depends(enforce_rate_limit)],
        responses={
            401: {"model": ErrorResponse},
            403: {"model": ErrorResponse},
            404: {"model": ErrorResponse},
            422: {"model": ErrorResponse},
            429: {"model": ErrorResponse},
        },
    )
    def create_consultation(payload: ConsultationRequest) -> ConsultationResponse:
        result = consult(payload.item_id, payload.question)
        return ConsultationResponse(**result)

    # ---------------------------------------------------------------- 任务与 SSE
    @app.post(
        "/api/v1/escalations",
        response_model=JobAccepted,
        status_code=202,
        summary="创建转人工任务（202 + job_id；需要 Idempotency-Key）",
        tags=["jobs"],
        dependencies=[
            Depends(require_permission("escalations:create")),
            Depends(enforce_rate_limit),
        ],
        responses={
            401: {"model": ErrorResponse},
            403: {"model": ErrorResponse},
            404: {"model": ErrorResponse},
            409: {"model": ErrorResponse},
            422: {"model": ErrorResponse},
            429: {"model": ErrorResponse},
        },
    )
    def create_escalation(
        payload: EscalationRequest,
        request: Request,
        response: Response,
        idempotency_key: str = Header(
            alias="Idempotency-Key",
            min_length=8,
            max_length=64,
            pattern=r"^[A-Za-z0-9._-]+$",
        ),
        principal: dict[str, Any] = Depends(get_current_principal),
    ) -> JobAccepted:
        request_id = getattr(request.state, "request_id", None)
        job, replayed = state.jobs.create_escalation(
            principal,
            payload.item_id,
            payload.reason,
            payload.callback_url,
            idempotency_key,
            request_id=str(request_id) if request_id else None,
        )
        location = f"/api/v1/jobs/{job['job_id']}"
        response.headers["Location"] = location
        return JobAccepted(
            job_id=str(job["job_id"]),
            status=str(job["status"]),
            location=location,
            replayed=replayed,
        )

    @app.get(
        "/api/v1/jobs/{job_id}",
        response_model=JobOut,
        summary="查询当前租户的任务状态（跨租户按 404）",
        tags=["jobs"],
        dependencies=[Depends(require_permission("jobs:read")), Depends(enforce_rate_limit)],
        responses={
            401: {"model": ErrorResponse},
            403: {"model": ErrorResponse},
            404: {"model": ErrorResponse},
            422: {"model": ErrorResponse},
            429: {"model": ErrorResponse},
        },
    )
    def get_job(
        job_id: str = Path(pattern=r"^job-[0-9a-f]{12}$"),
        principal: dict[str, Any] = Depends(get_current_principal),
    ) -> JobOut:
        job = state.jobs.store.get_job(job_id, str(principal["tenant_id"]))
        if job is None:
            raise AppError(404, "not_found", "任务不存在")
        return JobOut(
            job_id=str(job["job_id"]),
            status=str(job["status"]),
            attempts=int(job["attempts"]),
            item_id=str(job["item_id"]),
            result=job.get("result"),
            error_code=job.get("error_code"),
            webhook_status=job.get("webhook_status"),
            created_at=int(job["created_at"]),
            updated_at=int(job["updated_at"]),
        )

    @app.get(
        "/api/v1/jobs/{job_id}/events",
        summary="SSE 推送任务状态与进度（async generator）",
        tags=["jobs"],
        dependencies=[Depends(require_permission("jobs:read")), Depends(enforce_rate_limit)],
        responses={
            401: {"model": ErrorResponse},
            403: {"model": ErrorResponse},
            404: {"model": ErrorResponse},
            422: {"model": ErrorResponse},
            429: {"model": ErrorResponse},
        },
    )
    async def job_events(
        job_id: str = Path(pattern=r"^job-[0-9a-f]{12}$"),
        principal: dict[str, Any] = Depends(get_current_principal),
    ) -> StreamingResponse:
        tenant_id = str(principal["tenant_id"])
        job = state.jobs.store.get_job(job_id, tenant_id)
        if job is None:
            raise AppError(404, "not_found", "任务不存在")
        stream = state.jobs.event_stream(
            job_id,
            tenant_id,
            float(cfg.get("sse_timeout_seconds", 1.0)),
            float(cfg.get("sse_poll_interval_seconds", 0.05)),
        )
        return StreamingResponse(
            stream,
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    # ---------------------------------------------------------------- 教学演示路由
    @app.post(
        "/api/v1/lab/error",
        summary="教学演示：触发未捕获异常，验证 500 信封与日志（非平台端点）",
        tags=["lab"],
        dependencies=[Depends(require_permission("lab:error"))],
        responses={
            401: {"model": ErrorResponse},
            403: {"model": ErrorResponse},
            500: {"model": ErrorResponse},
        },
    )
    def lab_error() -> dict[str, str]:
        raise RuntimeError("lab failure for demo")

    app.add_middleware(RequestContextMiddleware, clock=active_clock)
    return app
