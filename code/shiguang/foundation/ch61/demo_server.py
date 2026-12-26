"""第 25 章教学回放服务。

这不是模型。它实现一个最小的 `POST /v1/chat/completions` 形状，按最近一条
user 定意图；商品编号优先当前消息，缺失时从最近 user 历史解析，方便在离线环境
演示 Streamlit 页面。它不联网、不调用任何模型、不需要 API key；`usage` 是教学
估算，不是真实 tokenizer 读数。真实对话请接第 15 章的 Ollama。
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

DEFAULT_PORT = 8767
_ITEM_RE = re.compile(r"SP\d{3}")

# 与案例圣经 §6.1 / 第 24 章 data.py 一致；改动要同步，避免两章商品事实漂移。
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
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length) if length else b"{}"
        try:
            payload: dict[str, Any] = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._send_json(
                400, {"error": {"code": "bad_request", "message": "请求体不是 UTF-8 JSON"}}
            )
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

        content = reply_for(messages)
        prompt_tokens = sum(
            estimate_tokens(str(message.get("content", "")))
            for message in messages
            if isinstance(message, dict)
        )
        body = {
            "id": "chatcmpl-teaching-ch25",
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
        self._send_json(200, body)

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
    # 教学服务要独占端口：Windows 上 SO_REUSEADDR 可能让两个进程同时“成功”绑定。
    allow_reuse_address = False
    allow_reuse_port = False


@contextlib.contextmanager
def serve(host: str = "127.0.0.1", port: int = 0) -> Iterator[str]:
    server = _Server((host, port), _Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://{host}:{server.server_port}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=1)


def run_forever(port: int = DEFAULT_PORT) -> int:
    try:
        server = _Server(("127.0.0.1", port), _Handler)
    except OSError as exc:
        print(f"端口 {port} 启动失败：{exc}")
        print(f"换端口：python demo_server.py --port {port + 1}")
        print(f"同时把 .env 的 SHIGUANG_CHAT_BASE 改成 http://127.0.0.1:{port + 1}")
        return 1
    print(f"教学回放服务已启动：http://127.0.0.1:{port}")
    print(
        "它返回预置回复，不是模型；另开终端运行 "
        "streamlit run app.py --server.address 127.0.0.1。Ctrl+C 停止。"
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="第 25 章教学回放服务（不是模型）")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    args = parser.parse_args()
    return run_forever(port=args.port)


if __name__ == "__main__":
    raise SystemExit(main())
