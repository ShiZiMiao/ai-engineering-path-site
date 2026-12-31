"""A5 FastAPI 后端：命令行入口。

用法（先设置环境变量 SHIGUANG_AUTH_SECRET 与 SHIGUANG_WEBHOOK_SECRET，见 .env.example；
也可把 .env.example 复制为 .env，create_app 启动时补进环境变量）：
  python main.py demo-routes
  python main.py demo-auth
  python main.py demo-authz
  python main.py demo-errors
  python main.py demo-observability
  python main.py demo-async
  python main.py demo-jobs
  python main.py demo-webhook
  python main.py openapi
  python main.py serve

全部离线运行（TestClient 进程内；Webhook 本地 MockTransport/回环）；教学桩，不是平台真实 API。
"""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import os
import sys
from typing import Any

import httpx
from fastapi.testclient import TestClient

from app import create_app
from async_demo import async_pair, async_ticker_pair, blocking_call_in_event_loop
from config import AUTH_SECRET_ENV, Clock, ConfigError
from facts import POLICY_RULES

DEMO_PASSWORD_ENV = "SHIGUANG_DEMO_PASSWORD"
DEMO_JOBS_FAIL = {"fail_times": 1, "error_code": "transient_error"}


def _demo_password() -> str:
    value = os.environ.get(DEMO_PASSWORD_ENV, "").strip()
    if not value:
        raise ConfigError(
            f"缺少环境变量：{DEMO_PASSWORD_ENV}；本地合成演示账号口令只从环境变量读取（参见 .env.example）"
        )
    return value


def _require_demo_password() -> str:
    """CLI 只读环境变量；测试夹具（tests）不经过这里。"""
    return _demo_password()


def _setup_logging() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")


def _client(app: Any = None, **kwargs: Any) -> TestClient:
    active_app = app if app is not None else create_app(**kwargs)
    return TestClient(active_app, raise_server_exceptions=False)


def _token(client: TestClient, username: str) -> str:
    response = client.post(
        "/api/v1/auth/token", json={"username": username, "password": _demo_password()}
    )
    if response.status_code != 200:
        raise RuntimeError(f"登录失败 {username}: {response.status_code} {response.text}")
    return str(response.json()["access_token"])


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def cmd_demo_routes(args: argparse.Namespace) -> int:
    app = create_app()
    client = _client(app)
    _require_demo_password()
    token = _token(client, "buyer_demo")
    print("=== 路由、Pydantic 校验与统一错误信封（教学服务，不是平台真实 API） ===")
    items = client.get("/api/v1/items", headers=_auth(token))
    item_ids = [item["item_id"] for item in items.json()]
    print(
        f"GET /api/v1/items -> status={items.status_code} count={len(items.json())} "
        f"item_ids={item_ids}"
    )
    print(f"facts 只读规则数={len(POLICY_RULES)}（未提供规则接口，仅内部只读事实）")
    item = client.get("/api/v1/items/SP003", headers=_auth(token))
    print(
        f"GET /api/v1/items/SP003 -> status={item.status_code} item={json.dumps(item.json(), ensure_ascii=False)}"
    )
    missing = client.get("/api/v1/items/SP999", headers=_auth(token))
    print(
        f"GET /api/v1/items/SP999 -> status={missing.status_code} error={json.dumps(missing.json(), ensure_ascii=False)}"
    )
    bad_field = client.post(
        "/api/v1/consultations",
        headers=_auth(token),
        json={"item_id": "SP003", "question": "成色怎么样？", "tenant_id": "tenant_b"},
    )
    print(
        f"POST /api/v1/consultations 带 tenant_id -> status={bad_field.status_code} "
        f"code={bad_field.json()['error']['code']}"
    )
    ok = client.post(
        "/api/v1/consultations",
        headers=_auth(token),
        json={"item_id": "SP003", "question": "成色怎么样？"},
    )
    print(
        f"POST /api/v1/consultations 正常 -> status={ok.status_code} body={json.dumps(ok.json(), ensure_ascii=False)}"
    )
    schema = client.get("/openapi.json").json()
    paths = sorted(path for path in schema["paths"] if path.startswith("/api/v1"))
    print(f"/openapi.json paths={paths}")
    print(
        f"/docs status={client.get('/docs').status_code} /redoc status={client.get('/redoc').status_code}"
    )
    print("（离线看 /openapi.json 或 python main.py openapi；/docs、/redoc 默认关闭）")
    return 0


def cmd_demo_auth(args: argparse.Namespace) -> int:
    app = create_app()
    client = _client(app)
    _require_demo_password()
    print("=== 认证：Session、JWT 与 401 分支（本地教学，非生产级认证系统） ===")
    no_cred = client.get("/api/v1/me")
    print(
        f"无凭证 GET /api/v1/me -> status={no_cred.status_code} code={no_cred.json()['error']['code']}"
    )
    wrong = client.post("/api/v1/auth/token", json={"username": "buyer_demo", "password": "wrong"})
    print(
        f"错密码 POST /api/v1/auth/token -> status={wrong.status_code} code={wrong.json()['error']['code']}"
    )
    token_resp = client.post(
        "/api/v1/auth/token", json={"username": "buyer_demo", "password": _demo_password()}
    )
    token = token_resp.json()["access_token"]
    print(
        f"JWT 登录 -> status={token_resp.status_code} token_type={token_resp.json()['token_type']}"
    )
    me = client.get("/api/v1/me", headers=_auth(token))
    print(
        f"GET /api/v1/me (JWT) -> status={me.status_code} body={json.dumps(me.json(), ensure_ascii=False)}"
    )
    tampered = client.get("/api/v1/me", headers=_auth(token[:-2] + "xx"))
    print(f"篡改 token -> status={tampered.status_code} code={tampered.json()['error']['code']}")
    session_client = _client(create_app(clock=Clock(start=1_800_000_000.0)))
    login = session_client.post(
        "/api/v1/auth/session", json={"username": "agent_demo", "password": _demo_password()}
    )
    print(
        f"Session 登录 -> status={login.status_code} cookie_set={bool(session_client.cookies.get('a05_session'))}"
    )
    me_session = session_client.get("/api/v1/me")
    print(
        f"GET /api/v1/me (Cookie) -> status={me_session.status_code} auth_method={me_session.json()['auth_method']}"
    )
    logout = session_client.post("/api/v1/auth/logout")
    print(
        f"Session 登出 -> status={logout.status_code} me_after_logout={session_client.get('/api/v1/me').status_code}"
    )
    login_again = session_client.post(
        "/api/v1/auth/session", json={"username": "agent_demo", "password": _demo_password()}
    )
    print(f"Session 重新登录 -> status={login_again.status_code}")
    session_client.app.state.a05.clock.advance(1801)
    expired = session_client.get("/api/v1/me")
    print(f"Session 过期 -> status={expired.status_code} code={expired.json()['error']['code']}")
    # 缺密钥启动失败（只移除 AUTH_SECRET 并禁用 .env 补值，演示后恢复）
    saved_auth = os.environ.pop(AUTH_SECRET_ENV, None)
    try:
        try:
            create_app(load_env=False)
            print("缺签名密钥 -> 未报错（不符合预期）")
        except ConfigError as exc:
            print(f"缺签名密钥 create_app -> ConfigError: {str(exc).split('；')[0]}")
    finally:
        if saved_auth is not None:
            os.environ[AUTH_SECRET_ENV] = saved_auth
    return 0


def cmd_demo_authz(args: argparse.Namespace) -> int:
    app = create_app()
    client = _client(app)
    _require_demo_password()
    print("=== 授权、RBAC 与多租户隔离（构造示例，合成账号/租户） ===")
    viewer = _token(client, "buyer_demo")
    support = _token(client, "agent_demo")
    admin = _token(client, "ops_demo")
    other = _token(client, "other_tenant_demo")
    body = {"item_id": "SP003", "reason": "买家要求人工（构造示例）"}
    viewer_write = client.post(
        "/api/v1/escalations",
        headers={**_auth(viewer), "Idempotency-Key": "idem-viewer-001"},
        json=body,
    )
    print(
        f"viewer POST /api/v1/escalations -> status={viewer_write.status_code} code={viewer_write.json()['error']['code']}"
    )
    support_write = client.post(
        "/api/v1/escalations",
        headers={**_auth(support), "Idempotency-Key": "idem-support-001"},
        json=body,
    )
    print(
        f"support POST /api/v1/escalations -> status={support_write.status_code} body={json.dumps(support_write.json(), ensure_ascii=False)}"
    )
    job_id = support_write.json()["job_id"]
    tenant_ok = client.get(f"/api/v1/jobs/{job_id}", headers=_auth(support))
    print(
        f"support 读本租户任务 -> status={tenant_ok.status_code} status_field={tenant_ok.json()['status']}"
    )
    tenant_other = client.get(f"/api/v1/jobs/{job_id}", headers=_auth(other))
    print(
        f"other_tenant 读同 job -> status={tenant_other.status_code} code={tenant_other.json()['error']['code']}"
    )
    forged = client.post(
        "/api/v1/escalations",
        headers={
            **_auth(support),
            "Idempotency-Key": "idem-support-002",
            "X-Tenant-Id": "tenant_b",
        },
        json={**body, "tenant_id": "tenant_b"},
    )
    print(
        f"请求体带 tenant_id -> status={forged.status_code} code={forged.json()['error']['code']}"
    )
    hinted = client.get("/api/v1/items", headers={**_auth(support), "X-Tenant-Id": "tenant_b"})
    print(
        f"header 租户提示被忽略（只读共享商品）-> status={hinted.status_code} count={len(hinted.json())}"
    )
    admin_ok = client.get("/api/v1/me", headers=_auth(admin))
    print(f"admin GET /api/v1/me -> status={admin_ok.status_code} role={admin_ok.json()['role']}")
    return 0


def cmd_demo_errors(args: argparse.Namespace) -> int:
    app = create_app(clock=Clock(start=1_800_000_000.0))
    client = _client(app)
    _require_demo_password()
    print("=== 统一错误信封与限流（合成请求夹具） ===")
    support = _token(client, "agent_demo")
    admin = _token(client, "ops_demo")

    def show(label: str, response: httpx.Response) -> None:
        body = response.json()
        err = body.get("error") if isinstance(body, dict) else None
        code = err.get("code") if err else None
        print(
            f"[{label}] status={response.status_code} code={code} "
            f"request_id_present={'request_id' in (err or {})} "
            f"retry_after={response.headers.get('Retry-After')}"
        )

    show("422 校验", client.get("/api/v1/items/not-an-id", headers=_auth(support)))
    show(
        "400 业务",
        client.post(
            "/api/v1/consultations",
            headers=_auth(support),
            json={"item_id": "SP003", "question": "!!!"},
        ),
    )
    show("401 无凭证", client.get("/api/v1/items"))
    show(
        "403 权限",
        client.get(
            "/api/v1/jobs/job-000000000000",
            headers=_auth(_token(client, "buyer_demo")),
        ),
    )
    show("404 不存在", client.get("/api/v1/items/SP999", headers=_auth(support)))
    first = client.post(
        "/api/v1/escalations",
        headers={**_auth(support), "Idempotency-Key": "idem-errors-001"},
        json={"item_id": "SP003", "reason": "买家要求人工"},
    )
    show("202 幂等创建", first)
    conflict = client.post(
        "/api/v1/escalations",
        headers={**_auth(support), "Idempotency-Key": "idem-errors-001"},
        json={"item_id": "SP003", "reason": "不同的请求体"},
    )
    show("409 幂等冲突", conflict)
    show("500 内部错误", client.post("/api/v1/lab/error", headers=_auth(admin)))
    limited_status = None
    for index in range(21):
        response = client.post(
            "/api/v1/escalations",
            headers={**_auth(support), "Idempotency-Key": f"idem-limit-{index:03d}"},
            json={"item_id": "SP003", "reason": "限流演示"},
        )
        if response.status_code == 429:
            limited_status = response
            break
    if limited_status is not None:
        show("429 限流", limited_status)
    else:
        print("[429 限流] 未触发（检查 rate_limits 配置）")
    other_support = _token(client, "other_tenant_demo")
    other_response = client.post(
        "/api/v1/escalations",
        headers={**_auth(other_support), "Idempotency-Key": "idem-limit-other-001"},
        json={"item_id": "SP003", "reason": "另一租户主体限流演示"},
    )
    support_again = client.post(
        "/api/v1/escalations",
        headers={**_auth(support), "Idempotency-Key": "idem-limit-after-001"},
        json={"item_id": "SP003", "reason": "窗口内仍被限流"},
    )
    print(
        f"[限流主体隔离] other_tenant support -> status={other_response.status_code}（另一主体计数不受影响）"
    )
    print(f"[限流窗口内] support 新 key -> status={support_again.status_code}（窗口未过仍 429）")
    client.app.state.a05.clock.advance(61)
    support_recovered = client.post(
        "/api/v1/escalations",
        headers={**_auth(support), "Idempotency-Key": "idem-limit-recovered-001"},
        json={"item_id": "SP003", "reason": "窗口恢复演示"},
    )
    print(
        f"[限流窗口恢复] support 等待 61s 后 -> status={support_recovered.status_code}（窗口恢复后 202）"
    )
    return 0


def cmd_demo_observability(args: argparse.Namespace) -> int:
    records: list[str] = []

    class Capture(logging.Handler):
        def emit(self, record: logging.LogRecord) -> None:
            if record.name == "a05.access":
                records.append(record.getMessage())

    handler = Capture()
    access_logger = logging.getLogger("a05.access")
    access_logger.addHandler(handler)
    access_logger.setLevel(logging.INFO)
    app = create_app()
    client = _client(app)
    try:
        _require_demo_password()
        token = _token(client, "agent_demo")
        print("=== Request ID 与结构化日志 ===")
        first = client.get(
            "/api/v1/items",
            headers={**_auth(token), "X-Request-ID": "req-demo-001"},
        )
        print(
            f"透传 X-Request-ID=req-demo-001 -> response_header={first.headers.get('X-Request-ID')}"
        )
        generated = client.get("/api/v1/items", headers=_auth(token))
        print(f"自动生成 -> response_header={generated.headers.get('X-Request-ID')}")
        bad = client.get(
            "/api/v1/items",
            headers={**_auth(token), "X-Request-ID": "short"},
        )
        print(
            f"非法 X-Request-ID=short 被替换 -> response_header={bad.headers.get('X-Request-ID')}"
        )
        client.post(
            "/api/v1/consultations",
            headers={**_auth(token), "X-Request-ID": "req-demo-pii"},
            json={"item_id": "SP003", "question": "联系我 13800000000"},
        )
        record = json.loads(records[-1])
        keys = [
            "event",
            "request_id",
            "user_id",
            "tenant_id",
            "role",
            "method",
            "route",
            "status",
            "latency_ms",
            "error_code",
        ]
        print(
            "最后一条日志字段: "
            + json.dumps({key: record.get(key) for key in keys}, ensure_ascii=False)
        )
        joined = "\n".join(records)
        print(
            "敏感串检查: "
            + json.dumps(
                {
                    "contains_token": token in joined,
                    "contains_cookie": "a05_session" in joined,
                    "contains_password": _demo_password() in joined,
                    "contains_pii": "13800000000" in joined,
                },
                ensure_ascii=False,
            )
        )
        print(f"本演示捕获 access 日志条数={len(records)}")
        print("（日志字段只取认证主体，不取 header/query 租户提示）")
    finally:
        access_logger.removeHandler(handler)
    return 0


def cmd_demo_async(args: argparse.Namespace) -> int:
    print("=== async 最小必要知识：并发 vs 阻塞事件循环与 SSE（构造示例） ===")
    concurrent = asyncio.run(async_pair(delay=0.05))
    blocking = asyncio.run(blocking_call_in_event_loop(delay=0.05))
    ticker = asyncio.run(async_ticker_pair(delay=0.05))
    print(f"两个 async 任务并发 -> elapsed_ms≈{concurrent['elapsed_ms']}（接近单个 delay≈50ms）")
    print(f"阻塞调用在 async def 里 -> elapsed_ms≈{blocking['elapsed_ms']} log={blocking['log']}")
    print(f"对照 ticker+await -> log={ticker}")
    app = create_app()
    client = _client(app)
    _require_demo_password()
    token = _token(client, "agent_demo")
    created = client.post(
        "/api/v1/escalations",
        headers={**_auth(token), "Idempotency-Key": "idem-async-001"},
        json={"item_id": "SP003", "reason": "买家要求人工"},
    )
    job_id = created.json()["job_id"]
    app.state.a05.jobs.process_available()
    print(f"SSE 事件流（/api/v1/jobs/{job_id}/events）:")
    with client.stream("GET", f"/api/v1/jobs/{job_id}/events", headers=_auth(token)) as response:
        print(f"content-type={response.headers.get('content-type')}")
        for index, line in enumerate(response.iter_lines()):
            if line.startswith("data: "):
                print(f"  data[{index}]={line[len('data: ') :]}")
            if index > 12:
                break
    unauth = client.get(f"/api/v1/jobs/{job_id}/events")
    print(f"SSE 未认证 -> status={unauth.status_code} code={unauth.json()['error']['code']}")
    return 0


def cmd_demo_jobs(args: argparse.Namespace) -> int:
    app = create_app()
    client = _client(app)
    manager = app.state.a05.jobs
    _require_demo_password()
    print("=== 异步任务：202、重试退避、终态与幂等（构造示例） ===")
    support = _token(client, "agent_demo")
    other = _token(client, "other_tenant_demo")
    body = {"item_id": "SP003", "reason": "买家要求人工"}
    headers = {**_auth(support), "Idempotency-Key": "idem-jobs-001"}
    first = client.post("/api/v1/escalations", headers=headers, json=body)
    replayed = client.post("/api/v1/escalations", headers=headers, json=body)
    conflict = client.post(
        "/api/v1/escalations",
        headers=headers,
        json={"item_id": "SP003", "reason": "不同请求体"},
    )
    print(
        f"首次创建 -> status={first.status_code} body={json.dumps(first.json(), ensure_ascii=False)}"
    )
    print(
        f"同 key 同体重放 -> status={replayed.status_code} same_job={first.json()['job_id'] == replayed.json()['job_id']} replayed={replayed.json()['replayed']}"
    )
    print(f"同 key 异体 -> status={conflict.status_code} code={conflict.json()['error']['code']}")
    job_id = first.json()["job_id"]
    cross = client.get(f"/api/v1/jobs/{job_id}", headers=_auth(other))
    print(f"跨租户查询 -> status={cross.status_code} code={cross.json()['error']['code']}")
    # 临时失败 1 次后成功
    manager.pending_fail_plan = dict(DEMO_JOBS_FAIL)
    retry_created = client.post(
        "/api/v1/escalations",
        headers={**_auth(support), "Idempotency-Key": "idem-jobs-002"},
        json={"item_id": "SP004", "reason": "临时失败后重试"},
    )
    retry_job_id = retry_created.json()["job_id"]
    manager.pending_fail_plan = {"permanent": "permanent_business_error"}
    failed_created = client.post(
        "/api/v1/escalations",
        headers={**_auth(support), "Idempotency-Key": "idem-jobs-003"},
        json={"item_id": "SP005", "reason": "永久失败"},
    )
    failed_job_id = failed_created.json()["job_id"]
    processed = manager.process_available()
    retry_job = client.get(f"/api/v1/jobs/{retry_job_id}", headers=_auth(support)).json()
    failed_job = client.get(f"/api/v1/jobs/{failed_job_id}", headers=_auth(support)).json()
    print(f"worker 处理任务数={processed}")
    print(
        f"临时失败重试后 -> status={retry_job['status']} attempts={retry_job['attempts']} events={[e['status'] for e in manager.store.events(retry_job_id, 'tenant_a')]}"
    )
    print(
        f"永久失败 -> status={failed_job['status']} attempts={failed_job['attempts']} error_code={failed_job['error_code']}"
    )
    print("（内存队列/任务/幂等记录：单进程、重启丢失、多实例不共享；生产队列为 L3 地图）")
    return 0


def cmd_demo_webhook(args: argparse.Namespace) -> int:
    received: list[dict[str, Any]] = []
    fail_delivery = {"enabled": False}

    def handler(request: httpx.Request) -> httpx.Response:
        received.append(
            {
                "headers": dict(request.headers),
                "body": request.content,
                "path": request.url.path,
            }
        )
        if fail_delivery["enabled"]:
            return httpx.Response(500, json={"ok": False})
        return httpx.Response(200, json={"ok": True})

    transport = httpx.MockTransport(handler)
    clock = Clock(start=1_800_000_000.0)
    app = create_app(clock=clock, webhook_transport=transport)
    client = _client(app)
    _require_demo_password()
    print("=== Webhook：HMAC 签名、验签、重放去重与 SSRF 边界（构造示例） ===")
    support = _token(client, "agent_demo")
    created = client.post(
        "/api/v1/escalations",
        headers={**_auth(support), "Idempotency-Key": "idem-webhook-001"},
        json={
            "item_id": "SP003",
            "reason": "买家要求人工",
            "callback_url": "http://127.0.0.1:9999/webhook",
        },
    )
    job_id = created.json()["job_id"]
    app.state.a05.jobs.process_available()
    job = client.get(f"/api/v1/jobs/{job_id}", headers=_auth(support)).json()
    first_req = received[0]
    headers = {str(k).lower(): str(v) for k, v in first_req["headers"].items()}
    print(f"任务终态 -> status={job['status']} webhook_status={job['webhook_status']}")
    print(
        f"回调头 -> event_id={headers.get('x-a05-event-id')} timestamp={headers.get('x-a05-timestamp')} signature={headers.get('x-a05-signature', '')[:18]}..."
    )
    receiver = app.state.a05.webhook_receiver
    body = first_req["body"]
    print(f"首次接收 -> {receiver.receive(headers, body)}")
    print(f"重放同一事件 -> {receiver.receive(headers, body)}")
    tampered = body.replace(b"succ", b"fail")
    print(f"篡改 body -> {receiver.receive(headers, tampered)}")
    clock.advance(3600)
    print(f"时间戳过期 -> {receiver.receive(headers, body)}")
    # 重新登录取新 token，验证非回环 callback_url 不会被拿到 401 掩盖
    support = _token(client, "agent_demo")
    bad_url = client.post(
        "/api/v1/escalations",
        headers={**_auth(support), "Idempotency-Key": "idem-webhook-002"},
        json={"item_id": "SP003", "reason": "外网地址", "callback_url": "http://example.com/hook"},
    )
    print(
        f"非回环 callback_url -> status={bad_url.status_code} code={bad_url.json()['error']['code']}"
    )
    # 投递重试：让 MockTransport 连续返回 500，任务仍成功但 webhook_status=failed
    fail_delivery["enabled"] = True
    before = len(received)
    retry_created = client.post(
        "/api/v1/escalations",
        headers={**_auth(support), "Idempotency-Key": "idem-webhook-003"},
        json={
            "item_id": "SP004",
            "reason": "回调重试",
            "callback_url": "http://127.0.0.1:9999/webhook",
        },
    )
    retry_job_id = retry_created.json()["job_id"]
    app.state.a05.jobs.process_available()
    retry_job = client.get(f"/api/v1/jobs/{retry_job_id}", headers=_auth(support)).json()
    delivery_attempts = [item for item in received[before:] if item["path"] == "/webhook"]
    print(
        f"投递重试 -> attempts={len(delivery_attempts)} job_status={retry_job['status']} "
        f"webhook_status={retry_job['webhook_status']}"
    )
    fail_delivery["enabled"] = False
    return 0


def _request_model_name(operation: dict[str, Any]) -> str:
    body = operation.get("requestBody", {})
    content = body.get("content", {}).get("application/json", {})
    schema = content.get("schema")
    if isinstance(schema, dict) and "$ref" in schema:
        return str(schema["$ref"]).rsplit("/", 1)[-1]
    return "none"


def _response_models(operation: dict[str, Any]) -> dict[str, str]:
    models: dict[str, str] = {}
    for code, response in sorted(operation.get("responses", {}).items()):
        content = response.get("content", {}).get("application/json", {})
        schema = content.get("schema", {})
        if isinstance(schema, dict) and "$ref" in schema:
            models[str(code)] = str(schema["$ref"]).rsplit("/", 1)[-1]
        elif isinstance(schema, dict) and schema.get("type") == "array":
            item = schema.get("items", {})
            ref = item.get("$ref") if isinstance(item, dict) else None
            models[str(code)] = str(ref).rsplit("/", 1)[-1] + "[]" if ref else "array"
        else:
            models[str(code)] = "object"
    return models


def _schema_fields(schema: dict[str, Any], components: dict[str, Any]) -> list[str]:
    if "$ref" in schema:
        name = str(schema["$ref"]).rsplit("/", 1)[-1]
        schema = components.get(name, {})
    properties = schema.get("properties", {})
    if not isinstance(properties, dict):
        return []
    return sorted(str(key) for key in properties)


def cmd_openapi(args: argparse.Namespace) -> int:
    app = create_app()
    schema = app.openapi()
    print(f"openapi={schema['openapi']} title={schema['info']['title']}")
    print("paths:")
    for path in sorted(schema["paths"]):
        for method, operation in sorted(schema["paths"][path].items()):
            if method not in {"get", "post", "put", "patch", "delete"}:
                continue
            request_model = _request_model_name(operation)
            response_models = _response_models(operation)
            print(
                f"  {method.upper()} {path} -> responses={response_models} request={request_model}"
            )
    schemes = sorted(schema.get("components", {}).get("securitySchemes", {}))
    print(f"securitySchemes={schemes}")
    print("schemas:")
    components = schema.get("components", {}).get("schemas", {})
    for name in sorted(components):
        fields = _schema_fields(components[name], components)
        print(f"  {name}: {fields}")
    print("（/docs、/redoc 默认关闭；离线看 /openapi.json 或本命令）")
    return 0


def cmd_serve(args: argparse.Namespace) -> int:
    import uvicorn

    app = create_app()
    print(f"教学服务只绑定回环地址：http://127.0.0.1:{args.port}")
    print(
        "serve 只提供接口，不处理任务队列：POST /api/v1/escalations 创建的任务会保持 queued；"
        "任务由 demo-jobs/demo-webhook 或测试驱动（process_available），见正文 §7。"
    )
    print("离线看 /openapi.json；Ctrl+C 停止。")
    uvicorn.run(app, host="127.0.0.1", port=int(args.port), log_level="info")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="A5 FastAPI 后端（离线教学；教学桩）")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("demo-routes", help="路由、Pydantic 校验与 OpenAPI")
    sub.add_parser("demo-auth", help="Session/JWT 认证与 401 分支")
    sub.add_parser("demo-authz", help="RBAC 与多租户隔离")
    sub.add_parser("demo-errors", help="统一错误信封与限流")
    sub.add_parser("demo-observability", help="Request ID 与结构化日志")
    sub.add_parser("demo-async", help="async 并发/阻塞对比与 SSE")
    sub.add_parser("demo-jobs", help="异步任务、重试与幂等")
    sub.add_parser("demo-webhook", help="Webhook 签名与验签")
    sub.add_parser("openapi", help="打印 OpenAPI 摘要")
    serve_parser = sub.add_parser("serve", help="本机回环启动（Uvicorn）")
    serve_parser.add_argument("--port", type=int, default=8769)
    return parser


def main(argv: list[str] | None = None) -> int:
    _setup_logging()
    args = build_parser().parse_args(argv)
    handlers = {
        "demo-routes": cmd_demo_routes,
        "demo-auth": cmd_demo_auth,
        "demo-authz": cmd_demo_authz,
        "demo-errors": cmd_demo_errors,
        "demo-observability": cmd_demo_observability,
        "demo-async": cmd_demo_async,
        "demo-jobs": cmd_demo_jobs,
        "demo-webhook": cmd_demo_webhook,
        "openapi": cmd_openapi,
        "serve": cmd_serve,
    }
    try:
        return int(handlers[args.command](args))
    except ConfigError as exc:
        print(f"配置错误：{exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
