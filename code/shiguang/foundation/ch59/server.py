"""第 23 章教学 HTTP 服务。

只在本机回环地址上监听，用标准库 `http.server` 演示：
- GET /api/items、GET /api/items/{item_id}
- POST /api/orders/preview（Bearer 鉴权）
- GET /lab/status/{code}、/lab/slow、/lab/stream（教学开关）

它不是平台真实 API：不联网、不写库、不创建订单、不校验真实密钥。
"""

from __future__ import annotations

import argparse
import json
import logging
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import parse_qs, urlparse

from config import api_key, load_env_file
from data import ITEMS, Item, find_item

HOST = "127.0.0.1"
PORT = 8765
MAX_BODY = 4096
LAB_CODES = {400, 404, 409, 429, 500, 502, 503}
LOG = logging.getLogger("ch23.server")


def _public_item(item: Item) -> Item:
    return {
        "item_id": item["item_id"],
        "title": item["title"],
        "condition": item["condition"],
        "category": item["category"],
        "price_yuan": item["price_yuan"],
    }


def _split_chunks(text: str, count: int) -> list[str]:
    """把文本均分成 count 段，不丢字符。"""
    if not text:
        return [""]
    count = max(1, min(count, len(text)))
    size, extra = divmod(len(text), count)
    chunks: list[str] = []
    start = 0
    for index in range(count):
        end = start + size + (1 if index < extra else 0)
        chunks.append(text[start:end])
        start = end
    return chunks


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "ShiguangTeaching/0.1"

    def log_message(self, fmt: str, *args: Any) -> None:
        LOG.info("%s %s", self.address_string(), fmt % args)

    # ---------- 基础响应 ----------

    def _send_json(
        self,
        status: int,
        payload: dict[str, Any],
        extra_headers: dict[str, str] | None = None,
    ) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        for key, value in (extra_headers or {}).items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(body)

    def _error(self, status: int, code: str, message: str) -> None:
        self._send_json(status, {"error": {"code": code, "message": message}})

    def _drain_body(self) -> None:
        """Read and discard the request body so the client sees the error instead of a reset."""
        length = int(self.headers.get("Content-Length", "0") or 0)
        if 0 < length <= MAX_BODY:
            self.rfile.read(length)
        elif length > MAX_BODY:
            self.close_connection = True

    def _read_json(self) -> dict[str, Any] | None:
        length = int(self.headers.get("Content-Length", "0") or 0)
        if length <= 0 or length > MAX_BODY:
            if length > MAX_BODY:
                self.close_connection = True  # 不读超长体，直接关连接
            self._error(400, "bad_request", "请求体需为 JSON，且不超过 4096 字节")
            return None
        raw = self.rfile.read(length)
        try:
            payload = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._error(400, "bad_request", "请求体不是合法 JSON")
            return None
        if not isinstance(payload, dict):
            self._error(400, "bad_request", "请求体需为 JSON 对象")
            return None
        return payload

    # ---------- 路由 ----------

    def do_GET(self) -> None:  # noqa: N802 - 基类约定
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)
        if path == "/api/items":
            self._list_items(query)
        elif path.startswith("/api/items/"):
            self._item_detail(path.rsplit("/", 1)[-1])
        elif path.startswith("/lab/status/"):
            self._lab_status(path.rsplit("/", 1)[-1])
        elif path == "/lab/slow":
            self._lab_slow(query)
        elif path == "/lab/stream":
            self._lab_stream(query)
        else:
            self._error(404, "not_found", f"路径不存在：{path}")

    def do_POST(self) -> None:  # noqa: N802 - 基类约定
        parsed = urlparse(self.path)
        if parsed.path == "/api/orders/preview":
            self._preview_order()
        else:
            self._error(404, "not_found", f"路径不存在：{parsed.path}")

    # ---------- /api ----------

    def _list_items(self, query: dict[str, list[str]]) -> None:
        try:
            limit = int(query.get("limit", ["20"])[0])
            offset = int(query.get("offset", ["0"])[0])
            if limit < 1 or limit > 100 or offset < 0:
                raise ValueError
        except ValueError:
            self._error(400, "bad_request", "limit 需为 1–100 的整数，offset 需为非负整数")
            return

        raw_price = query.get("max_price_yuan", [None])[0]
        max_price: int | None = None
        if raw_price is not None:
            try:
                max_price = int(raw_price)
            except ValueError:
                self._error(400, "bad_request", "max_price_yuan 需为整数")
                return

        category = query.get("category", [None])[0]
        rows = ITEMS
        if category:
            rows = [item for item in rows if item["category"] == category]
        if max_price is not None:
            rows = [
                item
                for item in rows
                if item["price_yuan"] is not None and item["price_yuan"] <= max_price
            ]

        total = len(rows)
        page = rows[offset : offset + limit]
        self._send_json(
            200,
            {
                "items": [_public_item(item) for item in page],
                "total": total,
                "limit": limit,
                "offset": offset,
            },
        )

    def _item_detail(self, item_id: str) -> None:
        item = find_item(item_id)
        if item is None:
            self._error(404, "not_found", f"商品不存在：{item_id}")
            return
        self._send_json(200, _public_item(item))

    def _preview_order(self) -> None:
        expected = api_key()
        if not expected:
            self._drain_body()
            self._error(503, "server_misconfigured", "服务端未配置 SHIGUANG_API_KEY")
            return
        auth = self.headers.get("Authorization", "")
        if not auth.startswith("Bearer ") or auth[len("Bearer ") :] != expected:
            self._drain_body()
            self._error(401, "unauthorized", "缺少或错误的 Authorization: Bearer <key>")
            return

        payload = self._read_json()
        if payload is None:
            return
        item_id = payload.get("item_id")
        quantity = payload.get("quantity")
        if (
            not isinstance(item_id, str)
            or not isinstance(quantity, int)
            or isinstance(quantity, bool)
            or quantity <= 0
        ):
            self._error(400, "invalid_quantity", "item_id 需为字符串，quantity 需为正整数")
            return

        item = find_item(item_id)
        if item is None:
            self._error(404, "not_found", f"商品不存在：{item_id}")
            return
        unit = item["price_yuan"]
        if unit is None:
            self._error(409, "price_on_request", f"{item_id} 为面议，无法自动算价")
            return

        self._send_json(
            200,
            {
                "item_id": item_id,
                "quantity": quantity,
                "unit_price_yuan": unit,
                "total_yuan": unit * quantity,
            },
        )

    # ---------- /lab：教学开关 ----------

    def _lab_status(self, raw_code: str) -> None:
        try:
            code = int(raw_code)
        except ValueError:
            self._error(400, "bad_request", "状态码需为整数")
            return
        if code not in LAB_CODES:
            allowed = "/".join(str(item) for item in sorted(LAB_CODES))
            self._error(400, "bad_request", f"本章 lab 只演示 {allowed}")
            return
        if code == 429:
            self._send_json(
                429,
                {"error": {"code": "rate_limited", "message": "请求太快，稍后再试"}},
                {"Retry-After": "1"},
            )
            return
        if code == 500:
            self._send_json(
                500,
                {"error": {"code": "internal_error", "message": "服务端内部错误（教学演示）"}},
            )
            return
        if code == 502:
            self._send_json(
                502,
                {"error": {"code": "bad_gateway", "message": "网关/上游错误（教学演示）"}},
            )
            return
        if code == 503:
            self._send_json(
                503,
                {"error": {"code": "unavailable", "message": "服务暂不可用（教学演示）"}},
            )
            return
        self._send_json(
            code,
            {"error": {"code": "lab_status", "message": f"教学演示：状态码 {code}"}},
        )

    def _lab_slow(self, query: dict[str, list[str]]) -> None:
        try:
            seconds = float(query.get("seconds", ["1"])[0])
        except ValueError:
            self._error(400, "bad_request", "seconds 需为数字")
            return
        seconds = max(0.0, min(seconds, 5.0))
        time.sleep(seconds)
        self._send_json(200, {"slept_seconds": seconds})

    def _lab_stream(self, query: dict[str, list[str]]) -> None:
        text = query.get("text", ["机械键盘 九成新"])[0]
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "close")
        self.end_headers()
        try:
            for index, chunk in enumerate(_split_chunks(text, 4), start=1):
                event = {"index": index, "delta": chunk}
                line = f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
                self.wfile.write(line.encode("utf-8"))
                self.wfile.flush()
                time.sleep(0.2)
            self.wfile.write(b"data: [DONE]\n\n")
            self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            LOG.info("客户端提前断开：%s", self.path)
        finally:
            self.close_connection = True


def create_server(host: str = HOST, port: int = PORT) -> ThreadingHTTPServer:
    httpd = ThreadingHTTPServer((host, port), Handler)
    httpd.daemon_threads = True
    return httpd


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    load_env_file()
    parser = argparse.ArgumentParser(description="第 23 章教学 HTTP 服务")
    parser.add_argument("--host", default=HOST)
    parser.add_argument("--port", type=int, default=PORT)
    args = parser.parse_args()
    httpd = create_server(args.host, args.port)
    host, port = httpd.server_address[:2]
    print(f"教学服务已启动：http://{host}:{port}")
    print("另开一个终端运行客户端；Ctrl+C 停止。")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()


if __name__ == "__main__":
    main()
