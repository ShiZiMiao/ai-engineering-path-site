"""A6 本地静态服务 + A5 同源代理（Python 标准库，只绑定 127.0.0.1）。

职责：
- 提供 static/ 下白名单静态文件（index.html、styles.css、app.js）；
- 只把 /api/v1/ 与只读 /openapi.json 代理到 A5（默认 http://127.0.0.1:8769），页面与接口同源；
- 逐块流式转发 SSE（text/event-stream），不缓冲完整响应再发；
- 用 ThreadingHTTPServer 并行处理请求，避免 SSE 长连接卡住页面其他请求；
- 提供教学演示端点 GET /api/demo/stream（a06 本地，不走 /api/v1/ 前缀，不转发 A5），
  标注“教学演示端点，不是 A5 接口或平台接口”；
- 拒绝白名单外路径、目录穿越、绝对 URI、非回环 Host、外部代理目标；
- 代理不修改 A5 的错误信封；日志不记 Cookie/Authorization/请求体。
"""

from __future__ import annotations

import http.client
import json
import logging
import select
import socket
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlsplit

from config import Settings

access_logger = logging.getLogger("a06.access")

# 静态白名单：URL 路径 -> (文件名, MIME)
STATIC_WHITELIST: dict[str, tuple[str, str]] = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/index.html": ("index.html", "text/html; charset=utf-8"),
    "/styles.css": ("styles.css", "text/css; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
}

PROXY_PREFIX = "/api/v1"
OPENAPI_PATH = "/openapi.json"

# 请求头透传给上游（其余丢弃；hop-by-hop 一律不传）
FORWARD_REQUEST_HEADERS = (
    "Accept",
    "Authorization",
    "Content-Type",
    "Cookie",
    "Idempotency-Key",
    "Origin",
    "X-Request-ID",
)

# 响应头从上游透传给客户端
FORWARD_RESPONSE_HEADERS = (
    "Cache-Control",
    "Content-Type",
    "Location",
    "Retry-After",
    "WWW-Authenticate",
    "X-Accel-Buffering",
    "X-Request-ID",
)

HOP_BY_HOP = {
    "connection",
    "keep-alive",
    "proxy-authenticate",
    "proxy-authorization",
    "te",
    "trailers",
    "transfer-encoding",
    "upgrade",
}

DEMO_STREAM_CHUNKS = (
    "教学演示第 1 块",
    "教学演示第 2 块",
    "教学演示第 3 块",
    "教学演示第 4 块",
)

MAX_REQUEST_BODY = 1_000_000


def _split_request_path(raw_path: str) -> tuple[str, str]:
    """把请求目标拆成 (path, query)；拒绝绝对 URI（防把本服务当开放代理）。"""
    if not raw_path.startswith("/") or raw_path.startswith("//"):
        raise ValueError("请求路径必须以 / 开头，不能是绝对 URI")
    parsed = urlsplit(raw_path)
    if parsed.scheme or parsed.netloc:
        raise ValueError("不允许绝对 URI 请求目标")
    return parsed.path, parsed.query


def _has_traversal(decoded_path: str) -> bool:
    if "\x00" in decoded_path or "\\" in decoded_path:
        return True
    return any(part == ".." for part in decoded_path.split("/"))


def _is_proxy_path(path: str) -> bool:
    return path == PROXY_PREFIX or path.startswith(PROXY_PREFIX + "/") or path == OPENAPI_PATH


def _is_demo_stream_path(path: str) -> bool:
    return path == "/api/demo/stream"


class A06RequestHandler(BaseHTTPRequestHandler):
    """单请求处理：静态白名单 / 同源代理 / 教学演示流式端点。"""

    protocol_version = "HTTP/1.1"
    server_version = "a06-local"
    settings: Settings  # 由 make_server 注入到 handler 类

    # ------------------------------------------------------------ 基础工具
    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return  # 静默默认 stderr 文本日志，改用结构化访问日志

    def _remote_is_loopback_host(self) -> bool:
        host = self.headers.get("Host", "")
        if not host:
            return False
        hostname = host.rsplit(":", 1)[0] if not host.startswith("[") else host
        return hostname in ("127.0.0.1", "localhost")

    def _send_json(
        self,
        status: int,
        payload: dict[str, Any],
        *,
        extra_headers: dict[str, str] | None = None,
    ) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        if extra_headers:
            for key, value in extra_headers.items():
                self.send_header(key, value)
        self.end_headers()
        self.wfile.write(body)
        self.wfile.flush()

    def _send_text(
        self,
        status: int,
        text: str,
        *,
        content_type: str = "text/plain; charset=utf-8",
    ) -> None:
        body = text.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
        self.wfile.flush()

    def _log_access(self, method: str, path: str, status: int, started: float, kind: str) -> None:
        record = {
            "event": "a06.request",
            "method": method,
            "path": path,
            "kind": kind,
            "status": status,
            "latency_ms": round((time.monotonic() - started) * 1000, 3),
        }
        access_logger.info(json.dumps(record, ensure_ascii=False, sort_keys=True))

    # ------------------------------------------------------------ 入口
    def do_GET(self) -> None:
        self._handle("GET")

    def do_POST(self) -> None:
        self._handle("POST")

    def do_PUT(self) -> None:
        self._handle("PUT")

    def do_PATCH(self) -> None:
        self._handle("PATCH")

    def do_DELETE(self) -> None:
        self._handle("DELETE")

    def _handle(self, method: str) -> None:
        started = time.monotonic()
        status = 500
        kind = "local"
        try:
            if not self._remote_is_loopback_host():
                status = 400
                self._send_json(
                    400, {"error": {"code": "bad_host", "message": "只接受本机回环 Host"}}
                )
                return
            try:
                raw_path, query = _split_request_path(self.path)
            except ValueError as exc:
                status = 400
                self._send_json(400, {"error": {"code": "bad_request_target", "message": str(exc)}})
                return
            decoded = unquote(raw_path)
            if _has_traversal(decoded):
                status = 400
                self._send_json(
                    400, {"error": {"code": "bad_path", "message": "拒绝目录穿越或非法路径"}}
                )
                return
            if _is_demo_stream_path(decoded):
                kind = "demo-stream"
                status = self._handle_demo_stream(method, decoded)
                return
            if _is_proxy_path(decoded):
                kind = "proxy"
                status = self._handle_proxy(method, decoded, query)
                return
            kind = "static"
            status = self._handle_static(method, decoded)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            status = 499
            self.close_connection = True
        except Exception:  # noqa: BLE001 - 兜底避免线程裸抛，返回统一 500 JSON
            status = 500
            try:
                self._send_json(
                    500,
                    {"error": {"code": "internal_error", "message": "a06 本地服务内部错误"}},
                )
            except OSError:
                self.close_connection = True
        finally:
            self._log_access(method, unquote(urlsplit(self.path).path), status, started, kind)

    # ------------------------------------------------------------ 静态白名单
    def _handle_static(self, method: str, path: str) -> int:
        if method != "GET":
            self._send_json(
                405,
                {"error": {"code": "method_not_allowed", "message": "静态资源只支持 GET"}},
            )
            return 405
        entry = STATIC_WHITELIST.get(path)
        if entry is None:
            self._send_json(404, {"error": {"code": "not_found", "message": "页面不存在"}})
            return 404
        filename, content_type = entry
        static_root = Path(self.settings.static_dir).resolve()
        target = (static_root / filename).resolve()
        if static_root not in target.parents:
            self._send_json(404, {"error": {"code": "not_found", "message": "页面不存在"}})
            return 404
        if not target.is_file():
            self._send_json(404, {"error": {"code": "not_found", "message": "页面不存在"}})
            return 404
        body = target.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)
        self.wfile.flush()
        return 200

    # ------------------------------------------------------------ 教学演示端点
    def _handle_demo_stream(self, method: str, path: str) -> int:
        if method != "GET":
            self._send_json(
                405, {"error": {"code": "method_not_allowed", "message": "演示端点只支持 GET"}}
            )
            return 405
        # 教学演示端点，不是 A5 接口或平台接口：只在 a06 本地生成事件，不访问 A5/外网。
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("X-Accel-Buffering", "no")
        self.send_header("Connection", "close")
        self.end_headers()
        self.close_connection = True
        delay = max(0, int(self.settings.stream_delay_ms)) / 1000.0
        try:
            for seq, text in enumerate(DEMO_STREAM_CHUNKS, start=1):
                event = {"stream": "demo", "seq": seq, "text": text}
                line = f"data: {json.dumps(event, ensure_ascii=False)}\n\n".encode("utf-8")
                self.wfile.write(line)
                self.wfile.flush()
                if delay > 0:
                    time.sleep(delay)
            self.wfile.write(b"data: [DONE]\n\n")
            self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            return 499
        return 200

    # ------------------------------------------------------------ 同源代理
    def _read_request_body(self) -> bytes:
        length_header = self.headers.get("Content-Length")
        if not length_header:
            return b""
        try:
            length = int(length_header)
        except ValueError as exc:
            raise ValueError("Content-Length 非法") from exc
        if length < 0 or length > MAX_REQUEST_BODY:
            raise ValueError("请求体过大或长度非法")
        return self.rfile.read(length) if length else b""

    def _handle_proxy(self, method: str, path: str, query: str) -> int:
        if path == OPENAPI_PATH and method not in ("GET", "HEAD"):
            self._send_json(
                405, {"error": {"code": "method_not_allowed", "message": "/openapi.json 只读"}}
            )
            return 405
        try:
            body = self._read_request_body()
        except ValueError as exc:
            self._send_json(400, {"error": {"code": "bad_request", "message": str(exc)}})
            return 400
        upstream_target = path + (f"?{query}" if query else "")

        conn = http.client.HTTPConnection(
            self.settings.api_host, self.settings.api_port, timeout=30
        )
        try:
            conn.putrequest(method, upstream_target, skip_host=True, skip_accept_encoding=True)
            conn.putheader("Host", f"{self.settings.api_host}:{self.settings.api_port}")
            for header in FORWARD_REQUEST_HEADERS:
                value = self.headers.get(header)
                if value is not None:
                    conn.putheader(header, value)
            if body or method in ("POST", "PUT", "PATCH"):
                conn.putheader("Content-Length", str(len(body)))
            conn.endheaders(body if body else None)
            upstream = conn.getresponse()
        except (ConnectionRefusedError, OSError, http.client.HTTPException):
            conn.close()
            self._send_json(
                502,
                {
                    "error": {
                        "code": "upstream_unavailable",
                        "message": (
                            f"无法连接 A5 服务（http://{self.settings.api_host}:"
                            f"{self.settings.api_port}）：请先按 A5 README 启动 A5"
                        ),
                    }
                },
            )
            return 502

        try:
            content_type = upstream.getheader("Content-Type", "") or ""
            if content_type.startswith("text/event-stream"):
                return self._stream_upstream_response(upstream)
            data = upstream.read()
            if self.settings.proxy_delay_ms > 0:
                time.sleep(self.settings.proxy_delay_ms / 1000.0)
            self._send_buffered_upstream(upstream, data)
            return int(upstream.status)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            return 499
        finally:
            conn.close()

    def _copy_upstream_headers(self, upstream: http.client.HTTPResponse) -> None:
        allowed = {name.lower() for name in FORWARD_RESPONSE_HEADERS}
        for key, value in upstream.getheaders():
            lowered = key.lower()
            if lowered in HOP_BY_HOP or lowered in ("content-length", "date", "server"):
                continue
            if lowered == "set-cookie":
                # 多条 Set-Cookie 需要逐条发送；Set-Cookie 也在代理白名单内
                self.send_header("Set-Cookie", value)
            elif lowered in allowed:
                self.send_header(key, value)

    def _send_buffered_upstream(self, upstream: http.client.HTTPResponse, data: bytes) -> None:
        self.send_response(upstream.status, upstream.reason)
        self._copy_upstream_headers(upstream)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        if data:
            self.wfile.write(data)
        self.wfile.flush()

    def _client_disconnected(self) -> bool:
        """客户端是否已关闭连接：本端读就绪且 peek 到 EOF（写缓冲不会立刻报错，需主动探测）。"""
        try:
            readable, _, _ = select.select([self.connection], [], [], 0)
            if not readable:
                return False
            return self.connection.recv(1, socket.MSG_PEEK) == b""
        except BlockingIOError:
            return False
        except (OSError, ValueError):
            return True

    def _stream_upstream_response(self, upstream: http.client.HTTPResponse) -> int:
        """逐块读上游并立即写出；客户端断开时主动关闭上游连接。"""
        self.send_response(upstream.status, upstream.reason)
        self._copy_upstream_headers(upstream)
        self.send_header("Connection", "close")
        self.end_headers()
        self.close_connection = True
        try:
            while True:
                if self._client_disconnected():
                    return 499
                chunk = upstream.read1(1024) if hasattr(upstream, "read1") else upstream.read(1024)
                if not chunk:
                    break
                if self._client_disconnected():
                    return 499
                self.wfile.write(chunk)
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            return 499
        finally:
            upstream.close()
        return int(upstream.status)


class A06Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def make_server(settings: Settings) -> A06Server:
    """创建只绑定 127.0.0.1 的并行 HTTP 服务。"""

    class BoundHandler(A06RequestHandler):
        pass

    BoundHandler.settings = settings
    server = A06Server(("127.0.0.1", int(settings.port)), BoundHandler)
    return server
