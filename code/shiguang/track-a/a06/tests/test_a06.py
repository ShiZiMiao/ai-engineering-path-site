"""A6 离线测试：静态服务、路径穿越、代理白名单/头/Cookie 转发、SSE 逐块转发、并发、演示端点、静态约定。

不依赖真实 A5 或浏览器：用标准库在测试内起一个假上游（临时端口）并断言转发行为。
"""

from __future__ import annotations

import http.client
import json
import threading
import time
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Iterator
from urllib.parse import urlsplit

import pytest

from config import ConfigError, build_settings, validate_api_base
from main import STATIC_DIR, run_checks
from serve import make_server


# ---------------------------------------------------------------- 假上游
class FakeUpstream:
    """可配置的假 A5 上游：记录收到的请求，按路径返回 JSON/SSE/Set-Cookie。"""

    def __init__(self) -> None:
        self.requests: list[dict[str, Any]] = []
        self.sse_release = threading.Event()
        self.sse_started = threading.Event()
        self.sse_closed = threading.Event()
        self.sse_chunk_delay = 0.05
        self.slow_seconds = 0.0

    def reset(self) -> None:
        self.requests.clear()
        self.sse_release.clear()
        self.sse_started.clear()
        self.sse_closed.clear()


class FakeUpstreamHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    upstream: FakeUpstream

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return

    def _read_body(self) -> bytes:
        length = int(self.headers.get("Content-Length") or 0)
        return self.rfile.read(length) if length else b""

    def _send_json(self, status: int, payload: Any, extra: dict[str, str] | None = None) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Request-ID", "req-from-fake")
        if extra:
            for key, value in extra.items():
                self.send_header(key, value)
        self.end_headers()
        self.wfile.write(body)

    def _handle(self, method: str) -> None:
        body = self._read_body()
        path = self.path
        self.upstream.requests.append(
            {
                "method": method,
                "path": path,
                "headers": {k.lower(): v for k, v in self.headers.items()},
                "body": body.decode("utf-8"),
            }
        )
        path_only = urlsplit(path).path
        authenticated = bool(self.headers.get("Authorization") or self.headers.get("Cookie"))
        if path_only == "/api/v1/items" and method == "GET":
            if not authenticated:
                self._send_json(
                    401,
                    {
                        "error": {
                            "code": "unauthenticated",
                            "message": "缺少认证凭证",
                            "request_id": "req-from-fake",
                        }
                    },
                )
                return
            self._send_json(200, [{"item_id": "SP001", "title": "模拟商品"}])
            return
        if path_only == "/api/v1/items/SP999" and method == "GET":
            if not authenticated:
                self._send_json(
                    401,
                    {
                        "error": {
                            "code": "unauthenticated",
                            "message": "缺少认证凭证",
                            "request_id": "req-from-fake",
                        }
                    },
                )
                return
            self._send_json(
                404,
                {
                    "error": {
                        "code": "not_found",
                        "message": "商品不存在",
                        "request_id": "req-from-fake",
                    }
                },
            )
            return
        if path_only == "/api/v1/auth/session" and method == "POST":
            self._send_json(
                200,
                {
                    "username": "agent_demo",
                    "role": "support",
                    "tenant_id": "tenant_a",
                    "expires_in": 1800,
                },
                extra={"Set-Cookie": "a05_session=fake-session-id; HttpOnly; SameSite=Lax; Path=/"},
            )
            return
        if path_only == "/api/v1/consultations" and method == "POST":
            self._send_json(200, {"item_id": "SP001", "answer": "教学桩回复", "stub": True})
            return
        if path_only == "/api/v1/escalations" and method == "POST":
            self._send_json(
                202,
                {
                    "job_id": "job-0123456789ab",
                    "status": "queued",
                    "location": "/api/v1/jobs/job-0123456789ab",
                    "replayed": False,
                },
                extra={"Location": "/api/v1/jobs/job-0123456789ab"},
            )
            return
        if path_only == "/api/v1/rate" and method == "GET":
            self._send_json(
                429,
                {
                    "error": {
                        "code": "rate_limited",
                        "message": "请求过于频繁",
                        "request_id": "req-from-fake",
                    }
                },
                extra={"Retry-After": "30"},
            )
            return
        if path_only == "/api/v1/slow" and method == "GET":
            time.sleep(self.upstream.slow_seconds)
            self._send_json(200, {"ok": True})
            return
        if path_only == "/api/v1/jobs/job-0123456789ab/events" and method == "GET":
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Connection", "close")
            self.end_headers()
            self.close_connection = True
            self.upstream.sse_started.set()
            seq = 0
            try:
                while not self.upstream.sse_release.is_set():
                    seq += 1
                    event = {
                        "job_id": "job-0123456789ab",
                        "seq": seq,
                        "status": "queued",
                        "attempts": 0,
                    }
                    self.wfile.write(f"data: {json.dumps(event)}\n\n".encode("utf-8"))
                    self.wfile.flush()
                    time.sleep(self.upstream.sse_chunk_delay)
                self.wfile.write(b"data: [DONE]\n\n")
                self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
                self.upstream.sse_closed.set()
            return
        if path_only == "/openapi.json" and method == "GET":
            self._send_json(200, {"openapi": "3.1.0", "paths": {}})
            return
        self._send_json(
            404,
            {
                "error": {
                    "code": "not_found",
                    "message": "上游无此路径",
                    "request_id": "req-from-fake",
                }
            },
        )

    def do_GET(self) -> None:
        self._handle("GET")

    def do_POST(self) -> None:
        self._handle("POST")


@contextmanager
def run_server(server: Any) -> Iterator[Any]:
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield server
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)


def raw_request(
    port: int,
    method: str,
    target: str,
    headers: dict[str, str] | None = None,
    body: bytes | None = None,
) -> tuple[int, dict[str, str], bytes]:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    try:
        conn.request(method, target, body=body, headers=headers or {})
        response = conn.getresponse()
        data = response.read()
        header_map = {k.lower(): v for k, v in response.getheaders()}
        return response.status, header_map, data
    finally:
        conn.close()


@pytest.fixture()
def fake_upstream() -> Iterator[tuple[FakeUpstream, int]]:
    fake = FakeUpstream()

    class BoundHandler(FakeUpstreamHandler):
        pass

    BoundHandler.upstream = fake
    server = ThreadingHTTPServer(("127.0.0.1", 0), BoundHandler)
    server.daemon_threads = True
    fake.port = server.server_address[1]  # type: ignore[attr-defined]
    with run_server(server):
        yield fake, server.server_address[1]


@pytest.fixture()
def client(fake_upstream: tuple[FakeUpstream, int]) -> Iterator[tuple[int, FakeUpstream]]:
    fake, upstream_port = fake_upstream
    settings = build_settings(
        static_dir=str(STATIC_DIR),
        port=0,
        api_base=f"http://127.0.0.1:{upstream_port}",
        demo_delay_ms=0,
    )
    server = make_server(settings)
    with run_server(server):
        yield server.server_address[1], fake


# ---------------------------------------------------------------- 配置
def test_validate_api_base_rejects_external_host() -> None:
    with pytest.raises(ConfigError):
        validate_api_base("http://example.com:8769")


def test_validate_api_base_rejects_missing_port_and_path() -> None:
    with pytest.raises(ConfigError):
        validate_api_base("http://127.0.0.1")
    with pytest.raises(ConfigError):
        validate_api_base("http://127.0.0.1:8769/extra")


def test_build_settings_defaults() -> None:
    settings = build_settings(static_dir=str(STATIC_DIR))
    assert settings.port == 8770
    assert settings.api_host == "127.0.0.1"
    assert settings.api_port == 8769
    assert settings.proxy_delay_ms == 0
    assert settings.stream_delay_ms == 300


def test_build_settings_demo_delay() -> None:
    settings = build_settings(static_dir=str(STATIC_DIR), demo_delay_ms=1500)
    assert settings.proxy_delay_ms == 1500
    assert settings.stream_delay_ms == 1500
    with pytest.raises(ConfigError):
        build_settings(static_dir=str(STATIC_DIR), demo_delay_ms=-1)


# ---------------------------------------------------------------- 静态服务
def test_static_whitelist_and_mime(client: tuple[int, FakeUpstream]) -> None:
    port, _ = client
    status, headers, body = raw_request(port, "GET", "/")
    assert status == 200
    assert headers["content-type"].startswith("text/html")
    assert b'lang="zh-CN"' in body
    status, headers, _ = raw_request(port, "GET", "/styles.css")
    assert status == 200 and headers["content-type"].startswith("text/css")
    status, headers, _ = raw_request(port, "GET", "/app.js")
    assert status == 200 and "javascript" in headers["content-type"]


def test_static_unknown_and_traversal_rejected(client: tuple[int, FakeUpstream]) -> None:
    port, _ = client
    assert raw_request(port, "GET", "/other")[0] == 404
    assert raw_request(port, "GET", "/../README.md")[0] == 400
    assert raw_request(port, "GET", "/%2e%2e/README.md")[0] == 400
    assert raw_request(port, "GET", "/static/..%5c..%5cREADME.md")[0] == 400


def test_static_only_get(client: tuple[int, FakeUpstream]) -> None:
    port, _ = client
    status, _, _ = raw_request(port, "POST", "/", body=b"{}")
    assert status == 405


def test_host_must_be_loopback(client: tuple[int, FakeUpstream]) -> None:
    port, _ = client
    status, _, _ = raw_request(port, "GET", "/", headers={"Host": "evil.example.com"})
    assert status == 400


# ---------------------------------------------------------------- 代理白名单与前缀
def test_proxy_forwards_get_and_headers(client: tuple[int, FakeUpstream]) -> None:
    port, fake = client
    status, headers, body = raw_request(
        port,
        "GET",
        "/api/v1/items",
        headers={"X-Request-ID": "req-client-123", "Cookie": "a05_session=abc"},
    )
    assert status == 200
    assert headers["x-request-id"] == "req-from-fake"
    payload = json.loads(body.decode("utf-8"))
    assert payload[0]["item_id"] == "SP001"
    assert fake.requests[-1]["path"] == "/api/v1/items"
    assert fake.requests[-1]["headers"]["x-request-id"] == "req-client-123"
    assert "a05_session=abc" in fake.requests[-1]["headers"]["cookie"]


def test_proxy_forwards_post_body_and_idempotency_key(client: tuple[int, FakeUpstream]) -> None:
    port, fake = client
    body = json.dumps({"item_id": "SP001", "reason": "需要人工核对"}).encode("utf-8")
    status, headers, _ = raw_request(
        port,
        "POST",
        "/api/v1/escalations",
        headers={"Content-Type": "application/json", "Idempotency-Key": "idem-12345678"},
        body=body,
    )
    assert status == 202
    assert headers["location"] == "/api/v1/jobs/job-0123456789ab"
    forwarded = fake.requests[-1]
    assert forwarded["headers"]["idempotency-key"] == "idem-12345678"
    assert json.loads(forwarded["body"])["item_id"] == "SP001"


def test_proxy_preserves_error_envelope_and_retry_after(client: tuple[int, FakeUpstream]) -> None:
    port, _ = client
    status, headers, body = raw_request(
        port, "GET", "/api/v1/rate", headers={"Cookie": "a05_session=abc"}
    )
    assert status == 429
    assert headers["retry-after"] == "30"
    payload = json.loads(body.decode("utf-8"))
    assert payload["error"]["code"] == "rate_limited"
    status, headers, body = raw_request(
        port, "GET", "/api/v1/items/SP999", headers={"Cookie": "a05_session=abc"}
    )
    assert status == 404
    assert json.loads(body.decode("utf-8"))["error"]["code"] == "not_found"


def test_proxy_forwards_authorization_header(client: tuple[int, FakeUpstream]) -> None:
    port, fake = client
    status, _, body = raw_request(
        port,
        "GET",
        "/api/v1/items",
        headers={"Authorization": "Bearer fake-token-abc"},
    )
    assert status == 200
    assert json.loads(body.decode("utf-8"))[0]["item_id"] == "SP001"
    assert fake.requests[-1]["headers"]["authorization"] == "Bearer fake-token-abc"


def test_items_require_login_like_a5(client: tuple[int, FakeUpstream]) -> None:
    port, _ = client
    status, _, body = raw_request(port, "GET", "/api/v1/items")
    assert status == 401
    assert json.loads(body.decode("utf-8"))["error"]["code"] == "unauthenticated"
    status, _, body = raw_request(port, "GET", "/api/v1/items/SP999")
    assert status == 401
    assert json.loads(body.decode("utf-8"))["error"]["code"] == "unauthenticated"
    status, _, body = raw_request(
        port, "GET", "/api/v1/items", headers={"Cookie": "a05_session=abc"}
    )
    assert status == 200
    assert len(json.loads(body.decode("utf-8"))) == 1


def test_proxy_access_log_omits_cookie_and_authorization(
    client: tuple[int, FakeUpstream], caplog: pytest.LogCaptureFixture
) -> None:
    port, _ = client
    with caplog.at_level("INFO", logger="a06.access"):
        status, _, _ = raw_request(
            port,
            "GET",
            "/api/v1/items",
            headers={
                "Cookie": "a05_session=secret-cookie-value",
                "Authorization": "Bearer secret-token-value",
            },
        )
    assert status == 200
    log_text = caplog.text
    assert "secret-cookie-value" not in log_text
    assert "secret-token-value" not in log_text
    assert "a05_session" not in log_text


def test_proxy_forwards_set_cookie(client: tuple[int, FakeUpstream]) -> None:
    port, _ = client
    body = json.dumps({"username": "agent_demo", "password": "password"}).encode("utf-8")
    status, headers, _ = raw_request(
        port,
        "POST",
        "/api/v1/auth/session",
        headers={"Content-Type": "application/json"},
        body=body,
    )
    assert status == 200
    cookie_header = headers.get("set-cookie", "")
    assert "a05_session=fake-session-id" in cookie_header
    assert "HttpOnly" in cookie_header


def test_proxy_allows_openapi_readonly(client: tuple[int, FakeUpstream]) -> None:
    port, _ = client
    status, _, body = raw_request(port, "GET", "/openapi.json")
    assert status == 200
    assert json.loads(body.decode("utf-8"))["openapi"] == "3.1.0"
    status, _, _ = raw_request(port, "POST", "/openapi.json", body=b"{}")
    assert status == 405


def test_proxy_rejects_non_whitelisted_paths(client: tuple[int, FakeUpstream]) -> None:
    port, fake = client
    before = len(fake.requests)
    assert raw_request(port, "GET", "/other")[0] == 404
    assert raw_request(port, "GET", "/api/v1x/items")[0] == 404
    assert raw_request(port, "GET", "/api/v1/../healthz")[0] == 400
    assert raw_request(port, "GET", "http://example.com/api/v1/items")[0] == 400
    assert raw_request(port, "GET", "//example.com/api/v1/items")[0] in (400, 404)
    assert len(fake.requests) == before


def test_proxy_upstream_down_returns_502_without_traceback() -> None:
    settings = build_settings(
        static_dir=str(STATIC_DIR), port=0, api_base="http://127.0.0.1:1", demo_delay_ms=0
    )
    server = make_server(settings)
    with run_server(server):
        port = server.server_address[1]
        status, _, body = raw_request(port, "GET", "/api/v1/items")
    assert status == 502
    text = body.decode("utf-8")
    assert "upstream_unavailable" in text
    assert "Traceback" not in text


# ---------------------------------------------------------------- SSE 逐块转发与并发
def test_sse_is_streamed_chunk_by_chunk(client: tuple[int, FakeUpstream]) -> None:
    port, fake = client
    fake.sse_chunk_delay = 0.05
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    try:
        conn.request("GET", "/api/v1/jobs/job-0123456789ab/events")
        response = conn.getresponse()
        assert response.status == 200
        assert response.getheader("Content-Type", "").startswith("text/event-stream")
        first_line = response.readline()
        assert first_line.startswith(b"data: ")
        assert fake.sse_release.is_set() is False  # 上游尚未结束，首块已到客户端
    finally:
        fake.sse_release.set()
        conn.close()


def test_sse_holding_connection_does_not_block_other_requests(
    client: tuple[int, FakeUpstream],
) -> None:
    port, fake = client
    fake.sse_chunk_delay = 0.01
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    try:
        conn.request("GET", "/api/v1/jobs/job-0123456789ab/events")
        response = conn.getresponse()
        assert response.status == 200
        assert fake.sse_started.wait(timeout=2)
        response.readline()
        # SSE 连接保持期间，另一个请求仍能返回
        started = time.monotonic()
        status, _, _ = raw_request(
            port, "GET", "/api/v1/items", headers={"Cookie": "a05_session=abc"}
        )
        elapsed = time.monotonic() - started
        assert status == 200
        assert elapsed < 2.0
        status, _, _ = raw_request(port, "GET", "/")
        assert status == 200
    finally:
        fake.sse_release.set()
        conn.close()


def test_sse_client_disconnect_closes_upstream(fake_upstream: tuple[FakeUpstream, int]) -> None:
    fake, upstream_port = fake_upstream
    fake.sse_chunk_delay = 0.05
    settings = build_settings(
        static_dir=str(STATIC_DIR),
        port=0,
        api_base=f"http://127.0.0.1:{upstream_port}",
        demo_delay_ms=0,
    )
    server = make_server(settings)
    try:
        with run_server(server):
            port = server.server_address[1]
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
            response = None
            try:
                conn.request("GET", "/api/v1/jobs/job-0123456789ab/events")
                response = conn.getresponse()
                assert response.status == 200
                assert fake.sse_started.wait(timeout=2)
                response.readline()
            finally:
                if response is not None:
                    response.close()  # 释放 HTTPResponse 持有的 socket 引用，否则 conn.close() 不会真正断开
                conn.close()
            assert fake.sse_closed.wait(timeout=3)
    finally:
        fake.sse_release.set()


def test_proxy_delay_only_when_demo_delay_set(fake_upstream: tuple[FakeUpstream, int]) -> None:
    fake, upstream_port = fake_upstream
    settings = build_settings(
        static_dir=str(STATIC_DIR),
        port=0,
        api_base=f"http://127.0.0.1:{upstream_port}",
        demo_delay_ms=120,
    )
    server = make_server(settings)
    with run_server(server):
        port = server.server_address[1]
        started = time.monotonic()
        status, _, _ = raw_request(
            port, "GET", "/api/v1/items", headers={"Cookie": "a05_session=abc"}
        )
        elapsed = time.monotonic() - started
    assert status == 200
    assert elapsed >= 0.1


# ---------------------------------------------------------------- 教学演示端点
def test_demo_stream_is_local_and_not_proxied(client: tuple[int, FakeUpstream]) -> None:
    port, fake = client
    before = len(fake.requests)
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    try:
        conn.request("GET", "/api/demo/stream")
        response = conn.getresponse()
        assert response.status == 200
        assert response.getheader("Content-Type", "").startswith("text/event-stream")
        lines = []
        while True:
            line = response.readline()
            if not line:
                break
            lines.append(line.decode("utf-8").strip())
    finally:
        conn.close()
    data_lines = [line for line in lines if line.startswith("data: ")]
    assert len(data_lines) == 5  # 4 块 + [DONE]
    assert data_lines[-1] == "data: [DONE]"
    first = json.loads(data_lines[0][len("data: ") :])
    assert first["stream"] == "demo"
    assert first["seq"] == 1
    assert len(fake.requests) == before  # 不访问 A5


def test_demo_stream_rejects_post(client: tuple[int, FakeUpstream]) -> None:
    port, _ = client
    assert raw_request(port, "POST", "/api/demo/stream", body=b"{}")[0] == 405


def test_demo_stream_unknown_subpath_404(client: tuple[int, FakeUpstream]) -> None:
    port, _ = client
    assert raw_request(port, "GET", "/api/demo/other")[0] == 404


# ---------------------------------------------------------------- 静态自检与页面约定
def test_static_checks_pass() -> None:
    results = run_checks(STATIC_DIR)
    failed = [name for name, ok, _ in results if not ok]
    assert failed == []


def test_static_checks_fail_on_unsafe_html(tmp_path: Path) -> None:
    for name in ("index.html", "styles.css", "app.js"):
        (tmp_path / name).write_text(
            (STATIC_DIR / name).read_text(encoding="utf-8"), encoding="utf-8"
        )
    html = (tmp_path / "index.html").read_text(encoding="utf-8")
    html = html.replace(
        "</body>",
        '<div onclick="alert(1)"></div><script src="https://cdn.example.com/x.js"></script></body>',
    )
    (tmp_path / "index.html").write_text(html, encoding="utf-8")
    results = run_checks(tmp_path)
    failed = [name for name, ok, _ in results if not ok]
    assert any("内联事件" in name for name in failed)
    assert any("外部" in name for name in failed)


def test_app_js_never_assigns_innerhtml() -> None:
    js = (STATIC_DIR / "app.js").read_text(encoding="utf-8")
    assert ".innerHTML" not in js
    assert "eval(" not in js
    assert "localStorage" not in js


def test_html_has_semantic_controls() -> None:
    html = (STATIC_DIR / "index.html").read_text(encoding="utf-8")
    for needle in (
        "<header>",
        "<main>",
        '<label for="username"',
        'aria-live="polite"',
        'type="submit"',
        'type="button"',
    ):
        assert needle in html
    assert "教学演示" in html
    assert "不是模型输出" in html
