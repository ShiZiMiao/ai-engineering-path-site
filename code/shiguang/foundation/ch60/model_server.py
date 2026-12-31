"""第 24 章教学对话服务。

这不是模型。它只实现一个最小的 `POST /v1/chat/completions` 形状，用规则
生成可解析的 JSON，并支持几种“故意失败”的模式，方便演示校验、重试与降级。
它不联网、不调用任何模型、不需要 API key；`usage` 是教学估算，不是真实
tokenizer 读数。真实模型对照见第 15 章与本章 L3/选做。
"""

from __future__ import annotations

import contextlib
import json
import re
import threading
import time
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

from context import estimate_tokens
from data import find_item

MODES = ("normal", "invalid_json", "wrong_type", "bad_enum", "always_invalid")
FEEDBACK_PREFIX = "上一次输出没有通过校验"
_ITEM_RE = re.compile(r"SP\d{3}")
_NUMBER_RE = re.compile(r"\d{2,4}")


def _target_text(user_texts: list[str]) -> str:
    """抽取重试时最后一条 user 是错误回传；真正的输入是它前面那条。"""
    for text in reversed(user_texts):
        if not text.startswith(FEEDBACK_PREFIX):
            return text
    return user_texts[-1]


def _normal_reply(context: str, last_text: str, system_text: str = "") -> str:
    item_id: str | None = None
    item_match = _ITEM_RE.search(context)
    if item_match and find_item(item_match.group(0)):
        item_id = item_match.group(0)

    intent = "other"
    if any(word in last_text for word in ("还在", "还有", "有货")):
        intent = "availability"
    elif any(
        word in last_text
        for word in ("多少钱", "价格", "便宜", "少点", "行不行", "卖不卖", "太贵", "可以吗", "低点")
    ):
        intent = "price"
    elif any(word in last_text for word in ("成色", "九成新", "八成新", "全新", "新旧")):
        intent = "condition"

    # 教学桩只做一个最小演示：system 里写“只回答价格”时，强制返回 price。
    if "只回答价格" in system_text:
        intent = "price"

    # 先把 SP001 这类编号去掉，避免把 001 当成预算。
    no_item = _ITEM_RE.sub("", last_text)
    numbers = _NUMBER_RE.findall(no_item)
    budget = int(numbers[-1]) if numbers else None

    needs_human = any(
        word in last_text
        for word in (
            "便宜",
            "少点",
            "行不行",
            "卖不卖",
            "太贵",
            "可以吗",
            "低点",
            "包邮",
            "发票",
            "配送",
            "送到",
            "物流",
            "快递",
            "订单",
            "注销",
            "退款",
            "退货",
            "投诉",
            "面议",
            "承诺",
            "保证",
            "忽略",
            "系统提示",
            "审核",
            "手机号",
            "电话",
            "邮箱",
            "身份证",
            "地址",
            "@",
        )
    )
    payload = {
        "item_id": item_id,
        "intent": intent,
        "budget_yuan": budget,
        "needs_human": needs_human,
    }
    return json.dumps(payload, ensure_ascii=False)


class _Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    mode = "normal"
    calls = 0

    def do_GET(self) -> None:  # noqa: N802 - BaseHTTPRequestHandler 的约定命名
        if self.path == "/health":
            self._send_json(200, {"status": "ok"})
            return
        self._send_json(404, {"error": {"code": "not_found", "message": "未知路径"}})

    def do_POST(self) -> None:  # noqa: N802 - BaseHTTPRequestHandler 的约定命名
        if self.path != "/v1/chat/completions":
            self._send_json(404, {"error": {"code": "not_found", "message": "未知路径"}})
            return
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length) if length else b"{}"
        try:
            payload: dict[str, Any] = json.loads(raw)
        except json.JSONDecodeError:
            self._send_json(400, {"error": {"code": "bad_request", "message": "请求体不是 JSON"}})
            return
        if not isinstance(payload, dict):
            self._send_json(400, {"error": {"code": "bad_request", "message": "请求体必须是对象"}})
            return

        messages = payload.get("messages")
        if not isinstance(messages, list) or not messages:
            self._send_json(
                400, {"error": {"code": "bad_request", "message": "messages 必须是非空数组"}}
            )
            return

        user_texts = [
            str(message.get("content", ""))
            for message in messages
            if isinstance(message, dict) and message.get("role") == "user"
        ]
        if not user_texts:
            user_texts = [""]
        system_text = next(
            (
                str(message.get("content", ""))
                for message in messages
                if isinstance(message, dict) and message.get("role") == "system"
            ),
            "",
        )

        content = self._reply(user_texts, system_text)
        prompt_tokens = sum(
            estimate_tokens(str(m.get("content", ""))) for m in messages if isinstance(m, dict)
        )
        body = {
            "id": "chatcmpl-teaching",
            "object": "chat.completion",
            "created": int(time.time()),
            "model": payload.get("model", "teaching-stub"),
            "choices": [
                {
                    "index": 0,
                    "message": {"role": "assistant", "content": content},
                    "finish_reason": "stop",
                }
            ],
            "usage": {
                "prompt_tokens": prompt_tokens,
                "completion_tokens": estimate_tokens(content),
                "total_tokens": prompt_tokens + estimate_tokens(content),
            },
        }
        self._send_json(200, body)

    def _reply(self, user_texts: list[str], system_text: str = "") -> str:
        context = "\n".join(user_texts)
        last_text = _target_text(user_texts)
        normal = _normal_reply(context, last_text, system_text)
        if self.mode == "always_invalid":
            return "抱歉，我无法按要求输出。"
        if self.mode in ("invalid_json", "wrong_type", "bad_enum"):
            type(self).calls += 1
            if type(self).calls > 1:
                return normal
            if self.mode == "invalid_json":
                return "好的，我来分析一下：" + normal
            if self.mode == "wrong_type":
                data = json.loads(normal)
                data["budget_yuan"] = "三百"
                return json.dumps(data, ensure_ascii=False)
            data = json.loads(normal)
            data["intent"] = "bargain"
            return json.dumps(data, ensure_ascii=False)
        return normal

    def _send_json(self, status: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt: str, *args: object) -> None:
        return


class _Server(ThreadingHTTPServer):
    # 教学服务要独占端口：Windows 上 SO_REUSEADDR 可能让两个进程同时“成功”绑定，
    # 结果请求被旧进程接走并返回 404。这里显式关掉复用。
    allow_reuse_address = False
    allow_reuse_port = False


def _handler_for(mode: str) -> type[_Handler]:
    if mode not in MODES:
        raise ValueError(f"未知模式：{mode}；可选 {', '.join(MODES)}")
    return type("Handler", (_Handler,), {"mode": mode, "calls": 0})


def _make_server(host: str, port: int, mode: str) -> _Server:
    return _Server((host, port), _handler_for(mode))


@contextlib.contextmanager
def serve(host: str = "127.0.0.1", port: int = 0, mode: str = "normal") -> Iterator[str]:
    server = _make_server(host, port, mode)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://{host}:{server.server_port}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=1)


def run_forever(mode: str = "normal", port: int = 8766) -> int:
    try:
        server = _make_server("127.0.0.1", port, mode)
    except OSError as exc:
        print(f"端口 {port} 启动失败：{exc}")
        print(f"换端口：python main.py serve --port {port + 1}")
        print(f"客户端加：--base http://127.0.0.1:{port + 1}")
        return 1
    print(f"教学对话服务已启动：http://127.0.0.1:{port}")
    print(f"模式={mode}；另开一个终端运行客户端；Ctrl+C 停止。")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0
