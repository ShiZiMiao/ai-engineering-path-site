"""本机回环最小服务：只监听 127.0.0.1，提供 /health 与 /version，输出结构化 JSON 日志。

只用于进程、端口、健康检查、优雅停机与日志字段的教学演示；
不访问外网、不调用模型/API、不读真实密钥。测试时由子进程起停，端口交给系统分配。
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import signal
import sys
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any


def _build_handler(version: str, env_name: str, logger: logging.Logger):
    class Handler(BaseHTTPRequestHandler):
        server_version = "shiguang-mini"
        protocol_version = "HTTP/1.1"

        def _json_response(
            self, status: int, payload: dict[str, Any], request_id: str, route: str, start: float
        ) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-Request-Id", request_id)
            self.end_headers()
            self.wfile.write(body)
            latency_ms = round((time.perf_counter() - start) * 1000, 2)
            logger.info(
                json.dumps(
                    {
                        "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
                        "level": "INFO",
                        "request_id": request_id,
                        "route": route,
                        "status": status,
                        "latency_ms": latency_ms,
                    },
                    ensure_ascii=False,
                )
            )

        def do_GET(self) -> None:  # noqa: N802 - BaseHTTPRequestHandler 约定
            start = time.perf_counter()
            request_id = self.headers.get("X-Request-Id") or uuid.uuid4().hex[:12]
            route = self.path.split("?", 1)[0]
            if route == "/health":
                self._json_response(200, {"status": "ok", "version": version}, request_id, route, start)
            elif route == "/version":
                self._json_response(200, {"version": version, "env": env_name}, request_id, route, start)
            else:
                self._json_response(404, {"status": "error", "error": "not_found"}, request_id, route, start)

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            # 关闭默认访问日志，统一走结构化日志。
            return

    return Handler


def _build_logger(log_path: str | Path | None) -> logging.Logger:
    logger = logging.getLogger("shiguang.mini")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()
    logger.propagate = False
    formatter = logging.Formatter("%(message)s")
    if log_path is None:
        handler: logging.Handler = logging.StreamHandler()
    else:
        Path(log_path).parent.mkdir(parents=True, exist_ok=True)
        handler = logging.FileHandler(log_path, encoding="utf-8")
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    return logger


class MiniHTTPServer(ThreadingHTTPServer):
    """不启用地址复用的回环服务：端口被占时 bind 失败，便于演示旧进程占端口。"""

    daemon_threads = True
    allow_reuse_address = False
    allow_reuse_port = False


def start_server(
    host: str = "127.0.0.1",
    port: int = 0,
    version: str = "0.1.0",
    env_name: str = "local",
    log_path: str | Path | None = None,
) -> tuple[ThreadingHTTPServer, threading.Thread, logging.Logger]:
    if host not in {"127.0.0.1", "localhost"}:
        raise ValueError("mini service 只监听本机回环地址 127.0.0.1")
    logger = _build_logger(log_path)
    server = MiniHTTPServer((host, port), _build_handler(version, env_name, logger))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, thread, logger


def stop_server(server: ThreadingHTTPServer, thread: threading.Thread) -> None:
    server.shutdown()
    server.server_close()
    thread.join(timeout=5)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="本机回环最小服务（只监听 127.0.0.1，用于进程/健康检查演示）")
    parser.add_argument("--host", default="127.0.0.1", choices=["127.0.0.1", "localhost"])
    parser.add_argument("--port", type=int, default=8080, help="0 表示由系统分配空闲端口，启动时会打印实际端口")
    parser.add_argument("--version", default="0.1.0")
    parser.add_argument("--env", dest="env_name", default="local")
    parser.add_argument("--log", default=None, help="结构化日志写入路径；缺省写标准输出")
    parser.add_argument(
        "--stop-on-stdin-eof",
        action="store_true",
        help="读到标准输入 EOF 时走优雅停机（供跨平台脚本/测试确定性停服；不改变 /health 行为）",
    )
    args = parser.parse_args(argv)
    server, thread, logger = start_server(args.host, args.port, args.version, args.env_name, args.log)
    port = server.server_address[1]
    print(json.dumps({"event": "started", "host": args.host, "port": port, "pid": os.getpid()}), flush=True)
    stop = threading.Event()

    def _handle_signal(signum: int, _frame: Any) -> None:
        logger.info(json.dumps({"event": "shutdown_requested", "signal": signum}))
        stop.set()

    for name in ("SIGINT", "SIGTERM", "SIGBREAK"):
        if hasattr(signal, name):
            signal.signal(getattr(signal, name), _handle_signal)

    if args.stop_on_stdin_eof:

        def _watch_stdin() -> None:
            try:
                while sys.stdin.readline():
                    pass
            except Exception:  # noqa: BLE001 - 读 stdin 失败按 EOF 处理
                pass
            logger.info(json.dumps({"event": "shutdown_requested", "signal": "stdin_eof"}))
            stop.set()

        threading.Thread(target=_watch_stdin, daemon=True).start()

    try:
        while not stop.is_set():
            stop.wait(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        stop_server(server, thread)
        logger.info(json.dumps({"event": "stopped", "port": port}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
