"""A tiny fake Ollama server for tests and offline demos.

It speaks just enough of ``POST /api/generate`` to exercise the client:
three streamed text chunks followed by a final object with metrics.
"""

from __future__ import annotations

import contextlib
import json
import threading
import time
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class _Handler(BaseHTTPRequestHandler):
    last_payload: dict[str, object] = {}

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(length) if length else b"{}"
        try:
            payload = json.loads(body)
        except json.JSONDecodeError:
            self.send_error(400, "invalid json")
            return
        if isinstance(payload, dict):
            type(self).last_payload = payload
        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson")
        self.end_headers()
        try:
            for text in ("标题：", "九成新", "机械键盘"):
                chunk = {"response": text, "done": False}
                self.wfile.write((json.dumps(chunk, ensure_ascii=False) + "\n").encode("utf-8"))
                self.wfile.flush()
                time.sleep(0.01)
            final = {
                "response": "",
                "done": True,
                "eval_count": 3,
                "eval_duration": 30_000_000,
                "prompt_eval_count": 10,
                "prompt_eval_duration": 10_000_000,
            }
            self.wfile.write((json.dumps(final, ensure_ascii=False) + "\n").encode("utf-8"))
            self.wfile.flush()
        except BrokenPipeError:
            return

    def log_message(self, fmt: str, *args: object) -> None:
        return


@contextlib.contextmanager
def serve() -> Iterator[str]:
    server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        host, port = server.server_address[0], server.server_address[1]
        yield f"http://{host}:{port}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2.0)
