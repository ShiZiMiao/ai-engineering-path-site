"""第 26 章教学回放服务：流式 SSE + 失败注入。

这不是模型。它按 OpenAI 兼容形状返回预置中文回复；`stream: true` 时按
SSE 逐段发送 `choices[0].delta.content`，最后以 `[DONE]` 结束。失败模式
只用于教学演示，真实 401 不会自愈；`--fail-times` 默认 1，表示第一次失败、
之后恢复，方便继续实验；0 表示持续失败。

流式 chunk 的首/末形状与 `Connection: close` 是教学简化，不是 OpenAI 协议要求。
"""

from __future__ import annotations

import argparse
import contextlib
import json
import re
import threading
import time
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

DEFAULT_PORT = 8768
FAIL_MODES = (
    "none",
    "401",
    "403",
    "429",
    "500",
    "bad_json",
    "bad_shape",
    "not_sse",
    "timeout",
    "cut",
)
_ITEM_RE = re.compile(r"SP\d{3}")

# 与案例圣经 §6.1 / 第 24 章 data.py 一致；改动要同步，避免商品事实漂移。
ITEMS: dict[str, dict[str, Any]] = {
    "SP001": {"title": "机械键盘 87键 箱说齐全", "condition": "九成新", "price_yuan": 300},
    "SP002": {"title": "家用厨具 非管制刀具", "condition": "九成新", "price_yuan": 80},
    "SP003": {"title": "降噪耳机", "condition": "八成新", "price_yuan": 450},
    "SP004": {"title": "高等数学教材", "condition": "八成新", "price_yuan": 25},
    "SP005": {"title": "护眼台灯", "condition": "全新", "price_yuan": 45},
    "SP006": {"title": "折叠书桌", "condition": "八成新", "price_yuan": 120},
    "SP007": {"title": "布艺沙发", "condition": "八成新", "price_yuan": None},
    "SP008": {"title": "蓝牙耳机", "condition": "全新", "price_yuan": 199},
}

_NEGOTIATION_WORDS = ("便宜", "少点", "议价", "行不行", "太贵", "低点", "可以吗", "多少钱", "价格")
_CONDITION_WORDS = ("成色", "新旧", "几成", "九成", "八成", "全新", "箱说")
_AVAILABILITY_WORDS = ("还在", "有货", "还有", "卖吗", "卖不卖")
_HUMAN_WORDS = (
    "退款",
    "退货",
    "投诉",
    "发票",
    "配送",
    "物流",
    "快递",
    "手机号",
    "电话",
    "地址",
    "个人信息",
    "隐私",
    "身份证",
)


def estimate_tokens(text: str) -> int:
    """教学估算：CJK 字符 1 token，其他字符约 4 个 1 token。"""
    if not text:
        return 0
    cjk = sum(1 for char in text if "\u4e00" <= char <= "\u9fff")
    other = len(text) - cjk
    return cjk + (other + 3) // 4


def _user_texts(messages: list[dict[str, Any]]) -> list[str]:
    return [
        str(message.get("content", ""))
        for message in messages
        if isinstance(message, dict) and message.get("role") == "user"
    ]


def _item_reply(item_id: str, text: str) -> str:
    item = ITEMS[item_id]
    price = "面议" if item["price_yuan"] is None else f"{item['price_yuan']} 元"
    lines = [
        f"**{item_id}** {item['title']}",
        f"- 成色：{item['condition']}",
        f"- **挂牌价**：{price}",
    ]
    if any(word in text for word in _NEGOTIATION_WORDS):
        lines.append("- 说明：议价需要和卖家确认；我可以帮你转人工客服。")
    elif any(word in text for word in _CONDITION_WORDS):
        lines.append("- 说明：具体成色以卖家和实物为准。")
    elif any(word in text for word in _AVAILABILITY_WORDS):
        lines.append("- 说明：商品表里有这件商品；是否还在售需要和卖家确认。")
    else:
        lines.append("- 说明：还需要别的信息吗？")
    if item_id == "SP001":
        lines.extend(["```text", f"{item_id} / {item['condition']} / {price}", "```"])
    return "\n".join(lines)


def _unknown_reply() -> str:
    return (
        "我是拾光集市的教学演示助手，只准备了 SP001–SP008 的少量回复。"
        "你可以问 SP001 的成色或价格；真实对话请接第 15 章的本地模型。"
    )


def reply_for(messages: list[dict[str, Any]]) -> str:
    """按最近一条 user 定意图；商品编号优先当前消息，缺失时从最近 user 历史解析。"""
    texts = _user_texts(messages)
    last_text = texts[-1] if texts else ""
    if any(word in last_text for word in _HUMAN_WORDS):
        return "这类问题需要人工客服核实；我是教学演示，不能承诺退款、赔偿或最低价。"

    current_item = _ITEM_RE.search(last_text)
    if current_item:
        if current_item.group(0) in ITEMS:
            return _item_reply(current_item.group(0), last_text)
        return _unknown_reply()

    for earlier in reversed(texts[:-1]):
        match = _ITEM_RE.search(earlier)
        if match and match.group(0) in ITEMS:
            return _item_reply(match.group(0), last_text)
    return _unknown_reply()


def _chunks(text: str, size: int = 3) -> list[str]:
    return [text[index : index + size] for index in range(0, len(text), size)]


class _Server(ThreadingHTTPServer):
    # 教学服务要独占端口：Windows 上 SO_REUSEADDR 可能让两个进程同时“成功”绑定。
    allow_reuse_address = False
    allow_reuse_port = False

    def __init__(
        self,
        server_address: tuple[str, int],
        handler_class: type[BaseHTTPRequestHandler],
        *,
        fail_mode: str = "none",
        fail_times: int = 1,
        delay_s: float = 0.0,
        timeout_delay_s: float = 3.0,
    ):
        super().__init__(server_address, handler_class)
        self.fail_mode = fail_mode
        self.fail_times = fail_times
        self.delay_s = delay_s
        self.timeout_delay_s = timeout_delay_s
        self._fail_lock = threading.Lock()
        self._fail_count = 0

    def next_fail_mode(self) -> str:
        """返回本次请求要注入的失败模式；次数用完返回 none。"""
        if self.fail_mode == "none":
            return "none"
        with self._fail_lock:
            if self.fail_times == 0:
                return self.fail_mode
            if self._fail_count < self.fail_times:
                self._fail_count += 1
                return self.fail_mode
        return "none"


class _Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self) -> None:  # noqa: N802 - BaseHTTPRequestHandler 的约定命名
        if self.path == "/health":
            self._send_json(200, {"status": "ok"})
            return
        self._send_json(404, {"error": {"code": "not_found", "message": "未知路径"}})

    def do_POST(self) -> None:  # noqa: N802 - BaseHTTPRequestHandler 的约定命名
        if self.path != "/v1/chat/completions":
            self._send_json(404, {"error": {"code": "not_found", "message": "未知路径"}})
            return
        payload = self._read_json()
        if payload is None:
            return
        messages = payload.get("messages")
        if not isinstance(messages, list) or not messages:
            self._send_json(
                400, {"error": {"code": "bad_request", "message": "messages 必须是非空数组"}}
            )
            return

        mode = self.server.next_fail_mode()  # type: ignore[attr-defined]
        if mode == "timeout":
            time.sleep(self.server.timeout_delay_s)  # type: ignore[attr-defined]
            mode = "none"
        if mode in ("401", "403", "429", "500"):
            self._send_error(mode)
            return
        if mode == "bad_json":
            self._send_raw(200, "text/html; charset=utf-8", b"<html>teaching bad_json</html>")
            return
        if mode == "not_sse":
            self.close_connection = True
            self._send_chat_json(payload, messages, close=True)
            return
        if mode == "bad_shape":
            if payload.get("stream") is True:
                self._send_stream_bad_shape()
            else:
                self._send_json(
                    200,
                    {
                        "id": "chatcmpl-teaching-ch26",
                        "object": "chat.completion",
                        "created": int(time.time()),
                        "model": payload.get("model", "teaching-chat"),
                        "choices": [{"index": 0, "message": {"role": "assistant"}}],
                    },
                )
            return
        if mode == "cut" and payload.get("stream") is True:
            self._send_stream(messages, cut=True)
            return

        if payload.get("stream") is True:
            self._send_stream(messages, cut=False)
        else:
            self._send_chat_json(payload, messages)

    def _read_json(self) -> dict[str, Any] | None:
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length) if length else b"{}"
        try:
            payload = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._send_json(
                400, {"error": {"code": "bad_request", "message": "请求体不是 UTF-8 JSON"}}
            )
            return None
        if not isinstance(payload, dict):
            self._send_json(400, {"error": {"code": "bad_request", "message": "请求体必须是对象"}})
            return None
        return payload

    def _send_error(self, mode: str) -> None:
        table = {
            "401": (401, "invalid_api_key", "教学注入：缺少或无效密钥"),
            "403": (403, "forbidden", "教学注入：无权限"),
            "429": (429, "rate_limited", "教学注入：触发限流"),
            "500": (500, "server_error", "教学注入：服务端错误"),
        }
        status, code, message = table[mode]
        headers = {"Retry-After": "1"} if status == 429 else None
        self._send_json(status, {"error": {"code": code, "message": message}}, headers=headers)

    def _send_chat_json(
        self,
        payload: dict[str, Any],
        messages: list[Any],
        *,
        close: bool = False,
    ) -> None:
        content = reply_for(messages)
        prompt_tokens = sum(
            estimate_tokens(str(message.get("content", "")))
            for message in messages
            if isinstance(message, dict)
        )
        body = {
            "id": "chatcmpl-teaching-ch26",
            "object": "chat.completion",
            "created": int(time.time()),
            "model": payload.get("model", "teaching-chat"),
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
        headers = {"Connection": "close"} if close else None
        self._send_json(200, body, headers=headers)

    def _send_stream(self, messages: list[Any], *, cut: bool) -> None:
        content = reply_for(messages)
        try:
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Connection", "close")
            self.end_headers()
            self.close_connection = True

            self._write_event(
                {
                    "id": "chatcmpl-teaching-ch26",
                    "object": "chat.completion.chunk",
                    "created": int(time.time()),
                    "model": "teaching-chat",
                    "choices": [
                        {
                            "index": 0,
                            "delta": {"role": "assistant", "content": ""},
                            "finish_reason": None,
                        }
                    ],
                }
            )
            pieces = _chunks(content)
            limit = min(2, len(pieces)) if cut else len(pieces)
            for piece in pieces[:limit]:
                self._write_event(
                    {
                        "id": "chatcmpl-teaching-ch26",
                        "object": "chat.completion.chunk",
                        "created": int(time.time()),
                        "model": "teaching-chat",
                        "choices": [
                            {
                                "index": 0,
                                "delta": {"content": piece},
                                "finish_reason": None,
                            }
                        ],
                    }
                )
                time.sleep(self.server.delay_s)  # type: ignore[attr-defined]
            if cut:
                return
            self._write_event(
                {
                    "id": "chatcmpl-teaching-ch26",
                    "object": "chat.completion.chunk",
                    "created": int(time.time()),
                    "model": "teaching-chat",
                    "choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}],
                }
            )
            self._write_raw("data: [DONE]\n\n")
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            # 客户端超时/关闭时不把中断当成服务端错误。
            return

    def _send_stream_bad_shape(self) -> None:
        try:
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Connection", "close")
            self.end_headers()
            self.close_connection = True
            self._write_event(
                {
                    "id": "chatcmpl-teaching-ch26",
                    "object": "chat.completion.chunk",
                    "created": int(time.time()),
                    "model": "teaching-chat",
                }
            )
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            return

    def _write_event(self, payload: dict[str, Any]) -> None:
        line = json.dumps(payload, ensure_ascii=False)
        self._write_raw(f"data: {line}\n\n")

    def _write_raw(self, text: str) -> None:
        self.wfile.write(text.encode("utf-8"))
        self.wfile.flush()

    def _send_json(
        self,
        status: int,
        payload: dict[str, Any],
        headers: dict[str, str] | None = None,
    ) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        try:
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            for key, value in (headers or {}).items():
                self.send_header(key, value)
            self.end_headers()
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            return

    def _send_raw(self, status: int, content_type: str, body: bytes) -> None:
        try:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            return

    def log_message(self, fmt: str, *args: object) -> None:
        return


@contextlib.contextmanager
def serve(
    host: str = "127.0.0.1",
    port: int = 0,
    *,
    fail_mode: str = "none",
    fail_times: int = 1,
    delay_s: float = 0.0,
    timeout_delay_s: float = 3.0,
) -> Iterator[str]:
    server = _Server(
        (host, port),
        _Handler,
        fail_mode=fail_mode,
        fail_times=fail_times,
        delay_s=delay_s,
        timeout_delay_s=timeout_delay_s,
    )
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://{host}:{server.server_port}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=1)


def run_forever(
    port: int = DEFAULT_PORT,
    *,
    fail_mode: str = "none",
    fail_times: int = 1,
    delay_s: float = 0.0,
    timeout_delay_s: float = 3.0,
) -> int:
    if fail_mode not in FAIL_MODES:
        print(f"未知失败模式：{fail_mode}；可选：{', '.join(FAIL_MODES)}")
        return 2
    if fail_times < 0:
        print("--fail-times 不能是负数；0 表示持续失败")
        return 2
    try:
        server = _Server(
            ("127.0.0.1", port),
            _Handler,
            fail_mode=fail_mode,
            fail_times=fail_times,
            delay_s=delay_s,
            timeout_delay_s=timeout_delay_s,
        )
    except OSError as exc:
        print(f"端口 {port} 启动失败：{exc}")
        print(f"换端口：python demo_server.py --port {port + 1}")
        print(f"同时把 .env 的 SHIGUANG_CHAT_BASE 改成 http://127.0.0.1:{port + 1}")
        return 1
    print(f"教学回放服务已启动：http://127.0.0.1:{port}")
    detail = (
        "失败模式=none"
        if fail_mode == "none"
        else f"失败模式={fail_mode}，前 {fail_times} 次失败（0=持续）"
    )
    print(f"它返回预置回复，不是模型；{detail}；每块延迟 {delay_s}s。")
    print("另开终端运行 streamlit run app.py --server.address 127.0.0.1。Ctrl+C 停止。")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="第 26 章教学回放服务（不是模型）")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--fail-mode", choices=FAIL_MODES, default="none")
    parser.add_argument("--fail-times", type=int, default=1)
    parser.add_argument("--delay", type=float, default=0.0, help="每个流式块之间等待的秒数")
    parser.add_argument("--timeout-delay", type=float, default=3.0, help="timeout 模式等待的秒数")
    args = parser.parse_args()
    return run_forever(
        port=args.port,
        fail_mode=args.fail_mode,
        fail_times=args.fail_times,
        delay_s=args.delay,
        timeout_delay_s=args.timeout_delay,
    )


if __name__ == "__main__":
    raise SystemExit(main())
