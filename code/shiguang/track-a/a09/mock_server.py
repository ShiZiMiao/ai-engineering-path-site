"""A9 本地 mock API（教学 demo，不是 A5、不是平台接口）。

用途：离线演示全栈联调中的契约、CORS 预检、Bearer/Cookie 鉴权、登录/登出、错误信封、上传 mock；
替代真实 A5 时很轻量，只读 fixtures/items.json，不联网、不落盘。

端点（与 A5 同形，另加 /api/v1/mock/uploads 教学端点）：
- GET  /healthz
- GET  /api/v1/me
- GET  /api/v1/items
- GET  /api/v1/items/{item_id}
- POST /api/v1/consultations
- POST /api/v1/auth/session       （教学 mock 登录：只认合成账号 buyer_demo + 本地占位口令）
- POST /api/v1/auth/logout        （清 Session Cookie）
- POST /api/v1/mock/uploads       （教学 mock，不落盘，stored=false）
- OPTIONS 任意路径                （CORS 预检）
"""

from __future__ import annotations

import json
import re
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from config import Settings
from cors import actual_headers, preflight_headers
from upload import handle_upload

BASE_DIR = Path(__file__).resolve().parent
ITEMS_PATH = BASE_DIR / "fixtures" / "items.json"

ITEM_ID_PATTERN = re.compile(r"^SP\d{3}$")
SESSION_COOKIE = "a05_session"
MOCK_SESSION_VALUE = "mock-session-constructed"
MOCK_PASSWORD = "password"
MOCK_PRINCIPAL = {
    "username": "buyer_demo",
    "role": "viewer",
    "tenant_id": "tenant_a",
}
ALLOWED_METHODS = ("GET", "POST", "OPTIONS")


def load_items() -> list[dict[str, Any]]:
    data = json.loads(ITEMS_PATH.read_text(encoding="utf-8"))
    return list(data["data"])


def error_payload(
    code: str, message: str, request_id: str, details: list[dict[str, str]] | None = None
) -> dict[str, Any]:
    error: dict[str, Any] = {"code": code, "message": message, "request_id": request_id}
    if details:
        error["details"] = details
    return {"error": error}


def authenticate(
    headers: dict[str, str], cookie_header: str, expected_token: str
) -> tuple[dict[str, Any] | None, str | None]:
    """返回 (principal, None) 或 (None, error_code)。Bearer 优先，其次 Session Cookie。"""
    authorization = headers.get("authorization")
    if authorization is not None:
        scheme, _, token = authorization.partition(" ")
        if scheme.lower() != "bearer" or not token:
            return None, "unauthenticated"
        if token.strip() != expected_token:
            return None, "invalid_token"
        return {**MOCK_PRINCIPAL, "auth_method": "jwt"}, None
    cookies: dict[str, str] = {}
    for part in cookie_header.split(";"):
        key, _, value = part.strip().partition("=")
        if key:
            cookies[key] = value
    session = cookies.get(SESSION_COOKIE)
    if not session:
        return None, "unauthenticated"
    if session != MOCK_SESSION_VALUE:
        return None, "invalid_token"
    return {**MOCK_PRINCIPAL, "auth_method": "session"}, None


class MockHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    settings: Settings
    items: list[dict[str, Any]] = []

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return

    # ------------------------------------------------------------ helpers
    def _origin(self) -> str | None:
        return self.headers.get("Origin")

    def _request_id(self) -> str:
        candidate = self.headers.get("X-Request-ID") or ""
        if re.fullmatch(r"[A-Za-z0-9._-]{8,64}", candidate):
            return candidate
        return "req-" + uuid.uuid4().hex[:12]

    def _send_json(
        self,
        status: int,
        payload: Any,
        request_id: str,
        extra_headers: dict[str, str] | None = None,
    ) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Request-ID", request_id)
        for key, value in actual_headers(self._origin(), self.settings.cors).items():
            self.send_header(key, value)
        for key, value in (extra_headers or {}).items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(body)

    def _read_body(self) -> bytes:
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0:
            return b""
        return self.rfile.read(length)

    def _auth(self, request_id: str) -> dict[str, Any] | None:
        principal, code = authenticate(
            {k.lower(): v for k, v in self.headers.items()},
            self.headers.get("Cookie") or "",
            self.settings.auth_token,
        )
        if principal is None:
            message = "缺少认证凭证" if code == "unauthenticated" else "令牌无效或已过期"
            self._send_json(
                401,
                error_payload(code or "unauthenticated", message, request_id),
                request_id,
                {"WWW-Authenticate": "Bearer"},
            )
            return None
        return principal

    # ------------------------------------------------------------ methods
    def do_OPTIONS(self) -> None:  # noqa: N802
        request_id = self._request_id()
        headers = preflight_headers(
            self._origin(),
            self.headers.get("Access-Control-Request-Method"),
            self.headers.get("Access-Control-Request-Headers"),
            self.settings.cors,
        )
        if headers is None:
            body = json.dumps(
                error_payload("forbidden", "来源或方法不在 CORS 白名单", request_id),
                ensure_ascii=False,
            ).encode("utf-8")
            self.send_response(403)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-Request-ID", request_id)
            self.send_header("Vary", "Origin")
            self.end_headers()
            self.wfile.write(body)
            return
        self.send_response(204)
        self.send_header("X-Request-ID", request_id)
        for key, value in headers.items():
            self.send_header(key, value)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self) -> None:  # noqa: N802
        request_id = self._request_id()
        path = self.path.split("?", 1)[0]
        if path == "/healthz":
            self._send_json(200, {"status": "ok"}, request_id)
            return
        if path in ("/api/v1/me", "/api/v1/items") or path.startswith("/api/v1/items/"):
            principal = self._auth(request_id)
            if principal is None:
                return
            if path == "/api/v1/me":
                self._send_json(200, principal, request_id)
                return
            if path == "/api/v1/items":
                self._send_json(200, self.items, request_id)
                return
            item_id = path[len("/api/v1/items/") :]
            self._get_item(item_id, request_id)
            return
        self._send_json(404, error_payload("not_found", "资源不存在", request_id), request_id)

    def _get_item(self, item_id: str, request_id: str) -> None:
        if not ITEM_ID_PATTERN.fullmatch(item_id):
            self._send_json(
                422,
                error_payload(
                    "validation_error",
                    "请求参数校验失败",
                    request_id,
                    [
                        {
                            "loc": "path.item_id",
                            "msg": "须匹配 ^SP\\d{3}$",
                            "type": "string_pattern_mismatch",
                        }
                    ],
                ),
                request_id,
            )
            return
        for item in self.items:
            if item["item_id"] == item_id:
                self._send_json(200, item, request_id)
                return
        self._send_json(404, error_payload("not_found", "商品不存在", request_id), request_id)

    def do_POST(self) -> None:  # noqa: N802
        request_id = self._request_id()
        path = self.path.split("?", 1)[0]
        body = self._read_body()
        if path == "/api/v1/consultations":
            if self._auth(request_id) is None:
                return
            self._consult(body, request_id)
            return
        if path == "/api/v1/mock/uploads":
            if self._auth(request_id) is None:
                return
            outcome = handle_upload(body, self.headers.get("Content-Type") or "", request_id)
            self._send_json(outcome.status_code, outcome.payload, request_id)
            return
        if path == "/api/v1/auth/session":
            self._session_login(body, request_id)
            return
        if path == "/api/v1/auth/logout":
            if self._auth(request_id) is None:
                return
            self._send_json(
                200,
                {"ok": True},
                request_id,
                {"Set-Cookie": "a05_session=; Max-Age=0; HttpOnly; SameSite=Lax; Path=/"},
            )
            return
        self._send_json(404, error_payload("not_found", "资源不存在", request_id), request_id)

    def _session_login(self, body: bytes, request_id: str) -> None:
        """教学 mock 登录：只接受合成账号 buyer_demo 与本地占位口令，不是真实认证。"""
        try:
            payload = json.loads(body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._send_json(
                400, error_payload("bad_request", "请求体不是合法 JSON", request_id), request_id
            )
            return
        if not isinstance(payload, dict):
            self._send_json(
                400, error_payload("bad_request", "请求体必须是 JSON 对象", request_id), request_id
            )
            return
        username = payload.get("username")
        password = payload.get("password")
        if username != MOCK_PRINCIPAL["username"] or password != MOCK_PASSWORD:
            self._send_json(
                401,
                error_payload("invalid_credentials", "用户名或密码错误", request_id),
                request_id,
                {"WWW-Authenticate": "Bearer"},
            )
            return
        body_payload = {
            "username": MOCK_PRINCIPAL["username"],
            "role": MOCK_PRINCIPAL["role"],
            "tenant_id": MOCK_PRINCIPAL["tenant_id"],
            "expires_in": 1800,
        }
        self._send_json(
            200,
            body_payload,
            request_id,
            {
                "Set-Cookie": (
                    f"{SESSION_COOKIE}={MOCK_SESSION_VALUE}; "
                    "HttpOnly; SameSite=Lax; Path=/; Max-Age=1800"
                )
            },
        )

    def _consult(self, body: bytes, request_id: str) -> None:
        try:
            payload = json.loads(body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._send_json(
                400, error_payload("bad_request", "请求体不是合法 JSON", request_id), request_id
            )
            return
        if not isinstance(payload, dict):
            self._send_json(
                400, error_payload("bad_request", "请求体必须是 JSON 对象", request_id), request_id
            )
            return
        details: list[dict[str, str]] = []
        for key in payload:
            if key not in ("item_id", "question"):
                details.append(
                    {"loc": key, "msg": "Extra inputs are not permitted", "type": "extra_forbidden"}
                )
        item_id = payload.get("item_id")
        if not isinstance(item_id, str) or not ITEM_ID_PATTERN.fullmatch(item_id):
            details.append(
                {"loc": "item_id", "msg": "须匹配 ^SP\\d{3}$", "type": "string_pattern_mismatch"}
            )
        question = payload.get("question")
        if not isinstance(question, str) or not question.strip():
            details.append({"loc": "question", "msg": "不能为空", "type": "missing"})
        elif len(question) > 200:
            details.append({"loc": "question", "msg": "最长 200 字", "type": "string_too_long"})
        if details:
            self._send_json(
                422,
                error_payload("validation_error", "请求参数校验失败", request_id, details),
                request_id,
            )
            return
        item = next((entry for entry in self.items if entry["item_id"] == item_id), None)
        if item is None:
            self._send_json(404, error_payload("not_found", "商品不存在", request_id), request_id)
            return
        answer = (
            f"{item['title']}：成色{item['condition']}，挂牌价 {item['price']}。"
            "（教学桩回复，不是模型输出，不新增平台规则）"
        )
        self._send_json(200, {"item_id": item_id, "answer": answer, "stub": True}, request_id)


def make_server(settings: Settings, port: int | None = None) -> ThreadingHTTPServer:
    """构造 mock 服务器；port=0 时由系统分配临时端口（测试用）。"""

    class BoundHandler(MockHandler):
        pass

    BoundHandler.settings = settings
    BoundHandler.items = load_items()
    host = settings.host
    return ThreadingHTTPServer((host, settings.port if port is None else port), BoundHandler)


def serve_forever(settings: Settings) -> None:
    server = make_server(settings)
    actual_port = server.server_address[1]
    print(f"mock 只监听回环地址：http://{settings.host}:{actual_port}/")
    print(
        "端点：/healthz、/api/v1/me、/api/v1/items、/api/v1/items/{item_id}、/api/v1/consultations、"
        "/api/v1/auth/session、/api/v1/auth/logout、/api/v1/mock/uploads"
    )
    print("上传是教学 mock：不落盘、stored=false；对象存储与生产上传归 A17")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
