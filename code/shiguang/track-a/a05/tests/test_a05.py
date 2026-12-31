"""A5 契约测试：路由/校验/OpenAPI、认证、授权与租户、错误/限流、Request ID/日志、
async/SSE、任务/重试/幂等与 Webhook。全部离线、合成账号/租户与构造场景。
"""

from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import logging
from typing import Any

import httpx
import jwt
import pytest
from fastapi.testclient import TestClient

from app import create_app
from async_demo import async_pair, async_ticker_pair, blocking_call_in_event_loop
from config import Clock, ConfigError, load_config
from schemas import EscalationRequest
from webhook import WebhookReceiver, encode_event, sign

PASSWORD = "password"
START = 1_800_000_000.0
AUTH_SECRET = "test-auth-secret-a05"
WEBHOOK_SECRET = "test-webhook-secret-a05"


@pytest.fixture(autouse=True)
def _secrets(monkeypatch: pytest.MonkeyPatch, tmp_path: Any) -> None:
    import config as config_module

    monkeypatch.setattr(config_module, "ENV_PATH", tmp_path / ".env")
    monkeypatch.setenv("SHIGUANG_AUTH_SECRET", AUTH_SECRET)
    monkeypatch.setenv("SHIGUANG_WEBHOOK_SECRET", WEBHOOK_SECRET)


def make_app(config: dict[str, Any] | None = None, **kwargs: Any) -> Any:
    clock = kwargs.pop("clock", None) or Clock(start=START)
    return create_app(config=config, clock=clock, **kwargs)


def make_client(app: Any = None, **kwargs: Any) -> tuple[Any, TestClient]:
    active = app if app is not None else make_app(**kwargs)
    return active, TestClient(active, raise_server_exceptions=False)


def token_for(client: TestClient, username: str) -> str:
    response = client.post("/api/v1/auth/token", json={"username": username, "password": PASSWORD})
    assert response.status_code == 200, response.text
    return str(response.json()["access_token"])


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


# ---------------------------------------------------------------- 配置与启动


def test_missing_secret_fails_startup(monkeypatch: pytest.MonkeyPatch, tmp_path: Any) -> None:
    import config as config_module

    monkeypatch.setattr(config_module, "ENV_PATH", tmp_path / "missing.env")
    monkeypatch.delenv("SHIGUANG_AUTH_SECRET")
    with pytest.raises(ConfigError) as excinfo:
        create_app()
    assert "SHIGUANG_AUTH_SECRET" in str(excinfo.value)
    monkeypatch.setenv("SHIGUANG_AUTH_SECRET", AUTH_SECRET)
    monkeypatch.delenv("SHIGUANG_WEBHOOK_SECRET")
    with pytest.raises(ConfigError) as excinfo2:
        create_app()
    assert "SHIGUANG_WEBHOOK_SECRET" in str(excinfo2.value)


def test_load_config_rejects_broken_file(tmp_path: Any) -> None:
    broken = tmp_path / "config.json"
    broken.write_text("{}", encoding="utf-8")
    with pytest.raises(ConfigError) as excinfo:
        load_config(broken)
    assert "缺少字段" in str(excinfo.value)
    bad_json = tmp_path / "bad.json"
    bad_json.write_text("not json", encoding="utf-8")
    with pytest.raises(ConfigError):
        load_config(bad_json)


def test_config_json_has_no_secret_fields() -> None:
    cfg = load_config()
    text = json.dumps(cfg, ensure_ascii=False).lower()
    assert "secret" not in text
    for account in cfg["accounts"]:
        assert account["password_hash"]
        assert "password" not in account
        assert set(account) >= {"username", "role", "tenant_id", "salt", "password_hash"}


# ---------------------------------------------------------------- 契约与错误信封


def test_routes_contract_and_docs_disabled() -> None:
    _, client = make_client()
    health = client.get("/healthz")
    assert health.status_code == 200 and health.json() == {"status": "ok"}
    token = token_for(client, "buyer_demo")
    items = client.get("/api/v1/items", headers=auth(token))
    assert items.status_code == 200
    payload = items.json()
    assert len(payload) == 8
    assert [item["item_id"] for item in payload] == [f"SP00{i}" for i in range(1, 9)]
    by_id = {item["item_id"]: item for item in payload}
    assert by_id["SP001"]["price_yuan"] == 300
    assert by_id["SP007"]["price_yuan"] is None
    assert by_id["SP007"]["price"] == "面议"

    item = client.get("/api/v1/items/SP003", headers=auth(token))
    assert item.status_code == 200 and item.json()["title"] == "降噪耳机"

    missing = client.get("/api/v1/items/SP999", headers=auth(token))
    assert missing.status_code == 404
    error = missing.json()["error"]
    assert error["code"] == "not_found"
    assert error["request_id"] == missing.headers["X-Request-ID"]

    bad_path = client.get("/api/v1/items/not-an-id", headers=auth(token))
    assert bad_path.status_code == 422
    assert bad_path.json()["error"]["code"] == "validation_error"
    assert bad_path.json()["error"]["details"]

    ok = client.post(
        "/api/v1/consultations",
        headers=auth(token),
        json={"item_id": "SP003", "question": "成色怎么样？"},
    )
    assert ok.status_code == 200
    body = ok.json()
    assert body["stub"] is True and "降噪耳机" in body["answer"]

    assert client.get("/docs").status_code == 404
    assert client.get("/redoc").status_code == 404


def test_extra_fields_and_tenant_in_body_return_422() -> None:
    _, client = make_client()
    viewer = token_for(client, "buyer_demo")
    support = token_for(client, "agent_demo")
    for path, token, body in (
        (
            "/api/v1/consultations",
            viewer,
            {"item_id": "SP003", "question": "成色", "tenant_id": "tenant_b"},
        ),
        (
            "/api/v1/escalations",
            support,
            {"item_id": "SP003", "reason": "人工", "tenant_id": "tenant_b"},
        ),
    ):
        response = client.post(
            path,
            headers={**auth(token), "Idempotency-Key": "idem-tenant-001"},
            json=body,
        )
        assert response.status_code == 422
        assert response.json()["error"]["code"] == "validation_error"
        locs = [detail["loc"] for detail in response.json()["error"]["details"]]
        assert any("tenant_id" in loc for loc in locs)


def test_openapi_contract_schema() -> None:
    app = make_app()
    schema = app.openapi()
    for path in (
        "/api/v1/items",
        "/api/v1/items/{item_id}",
        "/api/v1/consultations",
        "/api/v1/auth/token",
        "/api/v1/auth/session",
        "/api/v1/escalations",
        "/api/v1/jobs/{job_id}",
        "/api/v1/jobs/{job_id}/events",
    ):
        assert path in schema["paths"], path
    assert "HTTPBearer" in schema["components"]["securitySchemes"]
    response_404 = schema["paths"]["/api/v1/items/{item_id}"]["get"]["responses"]
    assert "404" in response_404
    error_schema = response_404["404"]["content"]["application/json"]["schema"]
    assert error_schema.get("$ref", "").endswith("/ErrorResponse")
    assert "ErrorResponse" in schema["components"]["schemas"]
    assert "EscalationRequest" in schema["components"]["schemas"]


# ---------------------------------------------------------------- 认证


def test_jwt_auth_flows() -> None:
    app, client = make_client()
    no_cred = client.get("/api/v1/me")
    assert no_cred.status_code == 401
    assert no_cred.json()["error"]["code"] == "unauthenticated"

    wrong = client.post("/api/v1/auth/token", json={"username": "buyer_demo", "password": "bad"})
    assert wrong.status_code == 401
    assert wrong.json()["error"]["code"] == "invalid_credentials"

    login = client.post("/api/v1/auth/token", json={"username": "buyer_demo", "password": PASSWORD})
    assert login.status_code == 200
    body = login.json()
    assert body["token_type"] == "bearer" and body["role"] == "viewer"
    assert body["tenant_id"] == "tenant_a" and body["expires_in"] == 900
    token = body["access_token"]

    me = client.get("/api/v1/me", headers=auth(token))
    assert me.status_code == 200
    assert me.json() == {
        "username": "buyer_demo",
        "role": "viewer",
        "tenant_id": "tenant_a",
        "auth_method": "jwt",
    }

    tampered = token[:-2] + ("aa" if not token.endswith("aa") else "bb")
    bad = client.get("/api/v1/me", headers=auth(tampered))
    assert bad.status_code == 401 and bad.json()["error"]["code"] == "invalid_token"

    wrong_alg = jwt.encode(
        {
            "sub": "buyer_demo",
            "role": "viewer",
            "tenant": "tenant_a",
            "iat": int(START),
            "exp": int(START) + 900,
        },
        AUTH_SECRET,
        algorithm="HS512",
    )
    assert client.get("/api/v1/me", headers=auth(wrong_alg)).status_code == 401

    app.state.a05.clock.advance(901)
    expired = client.get("/api/v1/me", headers=auth(token))
    assert expired.status_code == 401 and expired.json()["error"]["code"] == "invalid_token"


def test_session_login_logout_and_expiry() -> None:
    app, client = make_client()
    login = client.post(
        "/api/v1/auth/session", json={"username": "agent_demo", "password": PASSWORD}
    )
    assert login.status_code == 200
    assert client.cookies.get("a05_session")
    assert "httponly" in login.headers.get("set-cookie", "").lower()
    me = client.get("/api/v1/me")
    assert me.status_code == 200 and me.json()["auth_method"] == "session"

    logout = client.post("/api/v1/auth/logout")
    assert logout.status_code == 200
    assert client.get("/api/v1/me").status_code == 401

    login_again = client.post(
        "/api/v1/auth/session", json={"username": "agent_demo", "password": PASSWORD}
    )
    assert login_again.status_code == 200
    app.state.a05.clock.advance(1801)
    expired = client.get("/api/v1/me")
    assert expired.status_code == 401 and expired.json()["error"]["code"] == "invalid_token"


# ---------------------------------------------------------------- 授权与租户


def test_rbac_matrix_and_cross_tenant_404() -> None:
    _, client = make_client()
    viewer = token_for(client, "buyer_demo")
    support = token_for(client, "agent_demo")
    admin = token_for(client, "ops_demo")
    other = token_for(client, "other_tenant_demo")
    body = {"item_id": "SP003", "reason": "买家要求人工"}

    denied = client.post(
        "/api/v1/escalations",
        headers={**auth(viewer), "Idempotency-Key": "idem-viewer-001"},
        json=body,
    )
    assert denied.status_code == 403 and denied.json()["error"]["code"] == "forbidden"
    assert client.get("/api/v1/jobs/job-000000000000", headers=auth(viewer)).status_code == 403

    created = client.post(
        "/api/v1/escalations",
        headers={**auth(support), "Idempotency-Key": "idem-support-001"},
        json=body,
    )
    assert created.status_code == 202
    job_id = created.json()["job_id"]

    own = client.get(f"/api/v1/jobs/{job_id}", headers=auth(support))
    assert own.status_code == 200 and own.json()["item_id"] == "SP003"
    cross = client.get(f"/api/v1/jobs/{job_id}", headers=auth(other))
    assert cross.status_code == 404 and cross.json()["error"]["code"] == "not_found"

    assert client.get("/api/v1/me", headers=auth(admin)).json()["role"] == "admin"
    assert client.get("/api/v1/me", headers=auth(other)).json()["tenant_id"] == "tenant_b"

    # header/query 租户提示不参与归属判断
    hinted = client.post(
        "/api/v1/escalations",
        headers={**auth(support), "Idempotency-Key": "idem-hint-001", "X-Tenant-Id": "tenant_b"},
        json={"item_id": "SP004", "reason": "header 提示"},
    )
    assert hinted.status_code == 202
    hinted_job = client.get(f"/api/v1/jobs/{hinted.json()['job_id']}", headers=auth(support))
    assert hinted_job.status_code == 200
    items = client.get(
        "/api/v1/items?tenant_id=tenant_b",
        headers={**auth(support), "X-Tenant-Id": "tenant_b"},
    )
    assert items.status_code == 200 and len(items.json()) == 8


# ---------------------------------------------------------------- 错误信封与限流


def test_error_envelope_table_and_500_safe() -> None:
    _, client = make_client()
    support = token_for(client, "agent_demo")
    admin = token_for(client, "ops_demo")
    viewer = token_for(client, "buyer_demo")

    bad_request = client.post(
        "/api/v1/consultations",
        headers=auth(support),
        json={"item_id": "SP003", "question": "!!!"},
    )
    assert bad_request.status_code == 400
    assert bad_request.json()["error"]["code"] == "bad_request"

    method = client.delete("/api/v1/items", headers=auth(support))
    assert method.status_code == 405
    assert method.json()["error"]["code"] == "method_not_allowed"

    first = client.post(
        "/api/v1/escalations",
        headers={**auth(support), "Idempotency-Key": "idem-err-001"},
        json={"item_id": "SP003", "reason": "买家要求人工"},
    )
    assert first.status_code == 202 and "Location" in first.headers
    conflict = client.post(
        "/api/v1/escalations",
        headers={**auth(support), "Idempotency-Key": "idem-err-001"},
        json={"item_id": "SP003", "reason": "不同请求体"},
    )
    assert conflict.status_code == 409
    assert conflict.json()["error"]["code"] == "idempotency_conflict"

    viewer_forbidden = client.get("/api/v1/jobs/job-000000000000", headers=auth(viewer))
    assert viewer_forbidden.status_code == 403

    internal = client.post("/api/v1/lab/error", headers=auth(admin))
    assert internal.status_code == 500
    assert internal.json()["error"]["code"] == "internal_error"
    assert internal.json()["error"]["request_id"] == internal.headers["X-Request-ID"]
    text = internal.text
    assert "Traceback" not in text and "RuntimeError" not in text and "lab failure" not in text


def test_rate_limit_429_headers_and_isolation() -> None:
    config = load_config()
    config["rate_limits"] = {
        "default": {"limit": 60, "window_seconds": 60},
        "/api/v1/items": {"limit": 2, "window_seconds": 60},
    }
    app, client = make_client(make_app(config))
    support = token_for(client, "agent_demo")
    viewer = token_for(client, "buyer_demo")

    assert client.get("/api/v1/items", headers=auth(support)).status_code == 200
    assert client.get("/api/v1/items", headers=auth(support)).status_code == 200
    limited = client.get("/api/v1/items", headers=auth(support))
    assert limited.status_code == 429
    assert limited.json()["error"]["code"] == "rate_limited"
    retry_after = limited.headers["Retry-After"]
    assert retry_after.isdigit() and int(retry_after) > 0

    # 其他主体不受影响
    assert client.get("/api/v1/items", headers=auth(viewer)).status_code == 200
    # 等待窗口恢复
    app.state.a05.clock.advance(61)
    assert client.get("/api/v1/items", headers=auth(support)).status_code == 200


# ---------------------------------------------------------------- Request ID 与日志


def _access_records(caplog: pytest.LogCaptureFixture) -> list[dict[str, Any]]:
    return [
        json.loads(record.getMessage()) for record in caplog.records if record.name == "a05.access"
    ]


def test_request_id_and_structured_logs(caplog: pytest.LogCaptureFixture) -> None:
    _, client = make_client()
    token = token_for(client, "agent_demo")
    caplog.set_level(logging.INFO, logger="a05.access")
    caplog.clear()

    passed = client.get("/api/v1/items", headers={**auth(token), "X-Request-ID": "req-demo-001"})
    assert passed.headers["X-Request-ID"] == "req-demo-001"
    generated = client.get("/api/v1/items", headers=auth(token))
    assert generated.headers["X-Request-ID"] != "req-demo-001"
    assert len(generated.headers["X-Request-ID"]) == 32
    bad = client.get("/api/v1/items", headers={**auth(token), "X-Request-ID": "short"})
    assert bad.headers["X-Request-ID"] != "short"

    records = _access_records(caplog)
    assert len(records) == 3, "expected one structured access log per request"
    last = records[-1]
    for key in (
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
    ):
        assert key in last
    assert last["user_id"] == "agent_demo" and last["tenant_id"] == "tenant_a"
    assert last["role"] == "support" and last["route"] == "/api/v1/items"
    assert last["method"] == "GET" and last["status"] == 200 and last["error_code"] is None
    assert records[0]["request_id"] == "req-demo-001"
    assert all(record["request_id"] != "short" for record in records)

    # header 租户提示不进日志权威字段；PII 不进日志
    client.get(
        "/api/v1/items?tenant_id=tenant_b",
        headers={**auth(token), "X-Tenant-Id": "tenant_b", "X-Request-ID": "req-demo-002"},
    )
    tenant_record = next(r for r in _access_records(caplog) if r["request_id"] == "req-demo-002")
    assert tenant_record["tenant_id"] == "tenant_a"

    client.post(
        "/api/v1/consultations",
        headers={**auth(token), "X-Request-ID": "req-demo-003"},
        json={"item_id": "SP003", "question": "联系 13800000000"},
    )
    joined = "\n".join(
        record.getMessage() for record in caplog.records if record.name == "a05.access"
    )
    assert token not in joined
    assert PASSWORD not in joined
    assert "13800000000" not in joined
    assert "a05_session" not in joined
    assert "Authorization" not in joined

    # 400 仍带 request_id 与 error_code
    client.post(
        "/api/v1/consultations",
        headers={**auth(token), "X-Request-ID": "req-demo-004"},
        json={"item_id": "SP003", "question": "!!!"},
    )
    error_record = next(r for r in _access_records(caplog) if r["request_id"] == "req-demo-004")
    assert error_record["status"] == 400 and error_record["error_code"] == "bad_request"


def test_500_logs_error_code_and_returns_request_id(caplog: pytest.LogCaptureFixture) -> None:
    _, client = make_client()
    admin = token_for(client, "ops_demo")
    caplog.set_level(logging.INFO, logger="a05.access")
    caplog.clear()
    response = client.post(
        "/api/v1/lab/error", headers={**auth(admin), "X-Request-ID": "req-demo-500"}
    )
    assert response.status_code == 500
    assert response.headers["X-Request-ID"] == "req-demo-500"
    record = next(r for r in _access_records(caplog) if r["request_id"] == "req-demo-500")
    assert record["status"] == 500 and record["error_code"] == "internal_error"


# ---------------------------------------------------------------- async 与 SSE


def test_async_pair_vs_blocking_logs() -> None:
    concurrent = asyncio.run(async_pair(delay=0.05))
    assert concurrent["results"] == ["a", "b"]
    assert concurrent["elapsed_ms"] >= 40  # 两个 50ms 并发，不会比单个更短
    blocking = asyncio.run(blocking_call_in_event_loop(delay=0.05))
    assert blocking["log"] == ["block-start", "block-end", "tick0", "tick1", "tick2"]
    ticker = asyncio.run(async_ticker_pair(delay=0.05))
    assert ticker == ["wait-start", "tick0", "tick1", "wait-end"]


def test_sse_events_and_auth() -> None:
    app, client = make_client()
    support = token_for(client, "agent_demo")
    other = token_for(client, "other_tenant_demo")
    created = client.post(
        "/api/v1/escalations",
        headers={**auth(support), "Idempotency-Key": "idem-sse-001"},
        json={"item_id": "SP003", "reason": "买家要求人工"},
    )
    job_id = created.json()["job_id"]
    app.state.a05.jobs.process_available()

    with client.stream("GET", f"/api/v1/jobs/{job_id}/events", headers=auth(support)) as response:
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("text/event-stream")
        lines = [line for line in response.iter_lines() if line.startswith("data: ")]
    payloads = [json.loads(line[len("data: ") :]) for line in lines if line != "data: [DONE]"]
    assert lines[-1] == "data: [DONE]"
    statuses = [payload["status"] for payload in payloads]
    assert statuses == ["queued", "running", "succeeded"]
    assert all(payload["job_id"] == job_id for payload in payloads)
    assert payloads[0]["seq"] == 1 and payloads[-1]["seq"] == 3

    assert client.get(f"/api/v1/jobs/{job_id}/events").status_code == 401
    cross = client.get(f"/api/v1/jobs/{job_id}/events", headers=auth(other))
    assert cross.status_code == 404


def test_sse_pending_job_times_out_gracefully() -> None:
    config = load_config()
    config["sse_timeout_seconds"] = 0.02
    config["sse_poll_interval_seconds"] = 0.005
    _, client = make_client(make_app(config))
    support = token_for(client, "agent_demo")
    created = client.post(
        "/api/v1/escalations",
        headers={**auth(support), "Idempotency-Key": "idem-sse-002"},
        json={"item_id": "SP003", "reason": "未处理任务"},
    )
    job_id = created.json()["job_id"]
    with client.stream("GET", f"/api/v1/jobs/{job_id}/events", headers=auth(support)) as response:
        lines = [line for line in response.iter_lines() if line.startswith("data: ")]
    assert lines[0].startswith("data: ")
    assert lines[-1] == "data: [DONE]"
    assert "queued" in lines[0]


# ---------------------------------------------------------------- 任务、重试与幂等


def test_jobs_idempotency_and_retry() -> None:
    app, client = make_client(sleep_fn=lambda _: None)
    support = token_for(client, "agent_demo")
    other = token_for(client, "other_tenant_demo")
    manager = app.state.a05.jobs
    body = {"item_id": "SP003", "reason": "买家要求人工"}

    missing_key = client.post("/api/v1/escalations", headers=auth(support), json=body)
    assert missing_key.status_code == 422

    headers = {**auth(support), "Idempotency-Key": "idem-jobs-001"}
    first = client.post("/api/v1/escalations", headers=headers, json=body)
    assert first.status_code == 202
    accepted = first.json()
    assert accepted["status"] == "queued" and accepted["replayed"] is False
    assert accepted["location"] == f"/api/v1/jobs/{accepted['job_id']}"
    assert first.headers["Location"] == accepted["location"]

    replay = client.post("/api/v1/escalations", headers=headers, json=body)
    assert replay.status_code == 202
    assert replay.json()["job_id"] == accepted["job_id"] and replay.json()["replayed"] is True
    assert manager.store.job_count() == 1

    conflict = client.post(
        "/api/v1/escalations", headers=headers, json={"item_id": "SP003", "reason": "不同"}
    )
    assert (
        conflict.status_code == 409 and conflict.json()["error"]["code"] == "idempotency_conflict"
    )

    other_same_key = client.post(
        "/api/v1/escalations",
        headers={**auth(other), "Idempotency-Key": "idem-jobs-001"},
        json=body,
    )
    assert other_same_key.status_code == 202
    assert other_same_key.json()["job_id"] != accepted["job_id"]

    # 临时失败 2 次后成功（max_attempts=3）
    manager.pending_fail_plan = {"fail_times": 2, "error_code": "transient_error"}
    retry_created = client.post(
        "/api/v1/escalations",
        headers={**auth(support), "Idempotency-Key": "idem-jobs-002"},
        json={"item_id": "SP004", "reason": "临时失败"},
    )
    retry_id = retry_created.json()["job_id"]
    manager.pending_fail_plan = {"permanent": "permanent_business_error"}
    failed_created = client.post(
        "/api/v1/escalations",
        headers={**auth(support), "Idempotency-Key": "idem-jobs-003"},
        json={"item_id": "SP005", "reason": "永久失败"},
    )
    failed_id = failed_created.json()["job_id"]
    processed = manager.process_available()
    assert processed == 4  # 1 个普通 + 1 个 other + 重试任务 + 永久失败任务

    retry_job = client.get(f"/api/v1/jobs/{retry_id}", headers=auth(support)).json()
    assert retry_job["status"] == "succeeded" and retry_job["attempts"] == 3
    assert retry_job["result"]["item_id"] == "SP004"
    events = manager.store.events(retry_id, "tenant_a")
    assert [event["status"] for event in events] == [
        "queued",
        "running",
        "retrying",
        "running",
        "retrying",
        "running",
        "succeeded",
    ]
    assert [event["wait_ms"] for event in events if event["status"] == "retrying"] == [1000, 2000]

    failed_job = client.get(f"/api/v1/jobs/{failed_id}", headers=auth(support)).json()
    assert failed_job["status"] == "failed" and failed_job["attempts"] == 1
    assert failed_job["error_code"] == "permanent_business_error"

    # 再次运行 worker 不改变终态（幂等执行）
    assert manager.process_available() == 0
    again = client.get(f"/api/v1/jobs/{retry_id}", headers=auth(support)).json()
    assert again["status"] == "succeeded" and again["attempts"] == 3

    unknown = client.get("/api/v1/jobs/job-ffffffffffff", headers=auth(support))
    assert unknown.status_code == 404


def test_job_retry_backoff_uses_injected_sleep() -> None:
    waits: list[float] = []
    config = load_config()
    config["job_backoff_seconds"] = 0.5
    app, client = make_client(make_app(config, sleep_fn=waits.append))
    support = token_for(client, "agent_demo")
    manager = app.state.a05.jobs
    manager.pending_fail_plan = {"fail_times": 2, "error_code": "transient_error"}
    client.post(
        "/api/v1/escalations",
        headers={**auth(support), "Idempotency-Key": "idem-backoff-001"},
        json={"item_id": "SP003", "reason": "退避"},
    )
    manager.process_available()
    assert waits == [0.5, 1.0]


# ---------------------------------------------------------------- Webhook


def test_sign_is_hmac_sha256_over_timestamp_and_body() -> None:
    body = b'{"event_id":"evt-1"}'
    timestamp = "1800000000"
    expected = (
        "sha256="
        + hmac.new(
            WEBHOOK_SECRET.encode(), f"{timestamp}.".encode() + body, hashlib.sha256
        ).hexdigest()
    )
    assert sign(WEBHOOK_SECRET, timestamp, body) == expected


def test_webhook_receiver_verify_and_dedupe() -> None:
    clock = Clock(start=START)
    receiver = WebhookReceiver(WEBHOOK_SECRET, clock, tolerance_seconds=300)
    event = {"event_id": "evt-demo-1", "status": "succeeded"}
    body = encode_event(event)
    timestamp = str(int(START))
    headers = {
        "X-A05-Timestamp": timestamp,
        "X-A05-Signature": sign(WEBHOOK_SECRET, timestamp, body),
    }

    assert receiver.receive(headers, body) == {"status": 200, "reason": "ok", "duplicate": False}
    assert receiver.receive(headers, body) == {"status": 200, "reason": "ok", "duplicate": True}
    assert receiver.receive(headers, body.replace(b"succ", b"fail"))["reason"] == "bad_signature"
    assert receiver.receive({}, body)["reason"] == "missing_headers"
    assert (
        receiver.receive({"X-A05-Timestamp": "abc", "X-A05-Signature": "x"}, body)["reason"]
        == "invalid_timestamp"
    )
    bad_ts = str(int(START) - 1000)
    bad_headers = {"X-A05-Timestamp": bad_ts, "X-A05-Signature": sign(WEBHOOK_SECRET, bad_ts, body)}
    assert receiver.receive(bad_headers, body)["reason"] == "timestamp_expired"


def test_webhook_delivery_signature_and_retry() -> None:
    captured: list[httpx.Request] = []
    holder: dict[str, Any] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured.append(request)
        receiver = holder["app"].state.a05.webhook_receiver
        outcome = receiver.receive(dict(request.headers), request.content)
        return httpx.Response(outcome["status"], json=outcome)

    app = make_app(webhook_transport=httpx.MockTransport(handler))
    holder["app"] = app
    client = TestClient(app, raise_server_exceptions=False)
    support = token_for(client, "agent_demo")
    created = client.post(
        "/api/v1/escalations",
        headers={**auth(support), "Idempotency-Key": "idem-hook-001"},
        json={
            "item_id": "SP003",
            "reason": "买家要求人工",
            "callback_url": "http://127.0.0.1:9999/webhook",
        },
    )
    job_id = created.json()["job_id"]
    app.state.a05.jobs.process_available()
    job = client.get(f"/api/v1/jobs/{job_id}", headers=auth(support)).json()
    assert job["status"] == "succeeded" and job["webhook_status"] == "delivered"
    assert len(captured) == 1
    request = captured[0]
    assert request.url.path == "/webhook"
    timestamp = request.headers["X-A05-Timestamp"]
    assert request.headers["X-A05-Signature"] == sign(WEBHOOK_SECRET, timestamp, request.content)
    assert request.headers["X-A05-Event-Id"] == f"evt-{job_id}-succeeded"
    assert f"evt-{job_id}-succeeded" in app.state.a05.webhook_receiver.processed
    assert "13800000000" not in request.content.decode("utf-8")
    assert WEBHOOK_SECRET not in request.content.decode("utf-8")

    # 非回环 callback_url 返回 422
    rejected = client.post(
        "/api/v1/escalations",
        headers={**auth(support), "Idempotency-Key": "idem-hook-002"},
        json={"item_id": "SP003", "reason": "外网地址", "callback_url": "http://example.com/hook"},
    )
    assert rejected.status_code == 422 and rejected.json()["error"]["code"] == "validation_error"


def test_webhook_failure_retries_and_reports_failed() -> None:
    attempts: list[httpx.Request] = []
    waits: list[float] = []
    config = load_config()
    config["webhook_backoff_seconds"] = 0.25
    config["webhook_max_attempts"] = 3

    def failing_handler(request: httpx.Request) -> httpx.Response:
        attempts.append(request)
        return httpx.Response(500, json={"ok": False})

    app = make_app(
        config, webhook_transport=httpx.MockTransport(failing_handler), sleep_fn=waits.append
    )
    client = TestClient(app, raise_server_exceptions=False)
    support = token_for(client, "agent_demo")
    created = client.post(
        "/api/v1/escalations",
        headers={**auth(support), "Idempotency-Key": "idem-hook-003"},
        json={
            "item_id": "SP004",
            "reason": "回调失败",
            "callback_url": "http://127.0.0.1:9999/webhook",
        },
    )
    app.state.a05.jobs.process_available()
    job = client.get(f"/api/v1/jobs/{created.json()['job_id']}", headers=auth(support)).json()
    assert job["status"] == "succeeded"
    assert job["webhook_status"] == "failed"
    assert len(attempts) == 3
    assert waits == [0.25, 0.5]


def test_callback_url_validation_rules() -> None:
    ok = EscalationRequest(
        item_id="SP003", reason="人工", callback_url="http://127.0.0.1:9999/hook"
    )
    assert ok.callback_url == "http://127.0.0.1:9999/hook"
    https_ok = EscalationRequest(
        item_id="SP003", reason="人工", callback_url="https://127.0.0.1:9999/hook"
    )
    assert https_ok.callback_url == "https://127.0.0.1:9999/hook"
    EscalationRequest(item_id="SP003", reason="人工")
    for bad_url in (
        "http://example.com/hook",
        "http://127.0.0.1/hook",
        "ftp://127.0.0.1:9999/hook",
        "http://user:pass@127.0.0.1:9999/hook",
        "http://192.168.1.10:9999/hook",
    ):
        with pytest.raises(ValueError):
            EscalationRequest(item_id="SP003", reason="人工", callback_url=bad_url)


def test_invalid_rate_limit_config_fails_at_startup(monkeypatch: pytest.MonkeyPatch) -> None:
    bad = load_config()
    bad["rate_limits"] = {"default": {"limit": 0, "window_seconds": 60}}
    with pytest.raises(ConfigError) as excinfo:
        create_app(config=bad)
    assert "rate_limits" in str(excinfo.value)

    bad2 = load_config()
    bad2["rate_limits"] = {"default": {"limit": True, "window_seconds": 60}}
    with pytest.raises(ConfigError):
        create_app(config=bad2)


def test_env_file_fills_missing_env_without_overriding(tmp_path: Any) -> None:
    from config import load_env_file

    env_file = tmp_path / ".env"
    env_file.write_text(
        "# comment\nSHIGUANG_AUTH_SECRET=from-file\nSHIGUANG_WEBHOOK_SECRET='wh-from-file'\n",
        encoding="utf-8",
    )
    env: dict[str, str] = {}
    loaded = load_env_file(env_file, environ=env)
    assert loaded["SHIGUANG_AUTH_SECRET"] == "from-file"
    assert env["SHIGUANG_AUTH_SECRET"] == "from-file"
    assert env["SHIGUANG_WEBHOOK_SECRET"] == "wh-from-file"

    # 已存在的环境变量优先，不被 .env 覆盖
    env_file.write_text("SHIGUANG_AUTH_SECRET=from-file-2\n", encoding="utf-8")
    env = {"SHIGUANG_AUTH_SECRET": "from-env"}
    load_env_file(env_file, environ=env)
    assert env["SHIGUANG_AUTH_SECRET"] == "from-env"


def test_job_logs_and_stream_carry_request_id(caplog: pytest.LogCaptureFixture) -> None:
    app, client = make_client(sleep_fn=lambda _: None)
    support = token_for(client, "agent_demo")
    manager = app.state.a05.jobs
    caplog.set_level(logging.INFO, logger="a05.job")
    caplog.clear()
    manager.pending_fail_plan = {"fail_times": 1, "error_code": "transient_error"}
    created = client.post(
        "/api/v1/escalations",
        headers={**auth(support), "Idempotency-Key": "idem-log-001", "X-Request-ID": "req-job-001"},
        json={"item_id": "SP003", "reason": "带请求编号"},
    )
    assert created.status_code == 202
    job_id = created.json()["job_id"]
    manager.process_available()
    records = [
        json.loads(record.getMessage()) for record in caplog.records if record.name == "a05.job"
    ]
    assert any(
        r.get("event") == "job.created" and r.get("request_id") == "req-job-001" for r in records
    )
    attempts = [r for r in records if r.get("event") == "job.attempt"]
    assert [r["status"] for r in attempts] == ["running", "retrying", "running", "succeeded"]
    assert all(r["job_id"] == job_id for r in attempts)
    assert all(r["request_id"] == "req-job-001" for r in attempts)
    assert [r["attempt"] for r in attempts] == [1, 1, 2, 2]
    assert attempts[1]["wait_ms"] == 1000
    assert app.state.a05.jobs.store.get_job(job_id, "tenant_a")["request_id"] == "req-job-001"

    with client.stream(
        "GET",
        f"/api/v1/jobs/{job_id}/events",
        headers={**auth(support), "X-Request-ID": "req-sse-001"},
    ) as response:
        lines = [line for line in response.iter_lines() if line.startswith("data: ")]
    payloads = [json.loads(line[len("data: ") :]) for line in lines if line != "data: [DONE]"]
    assert all(payload["request_id"] == "req-job-001" for payload in payloads)


def test_sse_disconnect_cleanup() -> None:
    config = load_config()
    config["sse_timeout_seconds"] = 0.05
    config["sse_poll_interval_seconds"] = 0.01
    app, client = make_client(make_app(config))
    support = token_for(client, "agent_demo")
    manager = app.state.a05.jobs
    created = client.post(
        "/api/v1/escalations",
        headers={**auth(support), "Idempotency-Key": "idem-disconnect-001"},
        json={"item_id": "SP003", "reason": "断开清理"},
    )
    job_id = created.json()["job_id"]

    async def consume_then_close() -> None:
        stream = manager.event_stream(job_id, "tenant_a", timeout_seconds=5.0, poll_interval=0.01)
        first = await stream.__anext__()
        assert first.startswith("data: ")
        await stream.aclose()

    asyncio.run(consume_then_close())
    assert manager.active_streams == 0
    assert manager.closed_streams == 1
    # 结束后再开一次也能正常收尾
    with client.stream("GET", f"/api/v1/jobs/{job_id}/events", headers=auth(support)) as response:
        list(response.iter_lines())
    assert manager.active_streams == 0
    assert manager.closed_streams == 2


# ---------------------------------------------------------------- 边界与教学桩口径


def test_consultation_stub_and_facts_are_read_only() -> None:
    _, client = make_client()
    token = token_for(client, "buyer_demo")
    response = client.post(
        "/api/v1/consultations",
        headers=auth(token),
        json={"item_id": "SP003", "question": "成色怎么样？"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["stub"] is True and "不是模型输出" in body["answer"]
    assert "450元" in body["answer"]
    assert "SP003" not in body["answer"] and body["item_id"] == "SP003"
