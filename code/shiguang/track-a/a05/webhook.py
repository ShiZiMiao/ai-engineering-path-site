"""A5 Webhook：HMAC-SHA256 签名/验签、本地投递与重试、接收端幂等去重。

- 签名覆盖 timestamp + "." + body（UTF-8 字节），请求头 X-A05-Timestamp / X-A05-Signature；
- L1/L2 只允许本地回环回调地址或测试用 httpx.MockTransport；不访问外部网络；
- secret 只从环境变量读取，不进日志/响应；生产 HTTPS、SSRF 防护与托管投递只给 L3 地图。
"""

from __future__ import annotations

import hashlib
import hmac
import json
import time
from collections.abc import Callable
from typing import Any

import httpx


def sign(secret: str, timestamp: str, body: bytes) -> str:
    message = f"{timestamp}.".encode("utf-8") + body
    digest = hmac.new(secret.encode("utf-8"), message, hashlib.sha256).hexdigest()
    return f"sha256={digest}"


def build_event(job: dict[str, Any], now: float) -> dict[str, Any]:
    event: dict[str, Any] = {
        "event_id": f"evt-{job['job_id']}-{job['status']}",
        "event": "escalation.job",
        "job_id": job["job_id"],
        "status": job["status"],
        "item_id": job["item_id"],
        "error_code": job.get("error_code"),
        "occurred_at": int(now),
    }
    if job.get("status") == "succeeded":
        event["result"] = job.get("result")
    return event


def encode_event(event: dict[str, Any]) -> bytes:
    text = json.dumps(event, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return text.encode("utf-8")


class WebhookSender:
    def __init__(
        self,
        config: dict[str, Any],
        secret: str,
        clock: Any,
        transport: httpx.BaseTransport | None = None,
        sleep_fn: Callable[[float], None] | None = None,
    ) -> None:
        self.config = config
        self.secret = secret
        self.clock = clock
        self.transport = transport
        self.sleep_fn = sleep_fn if sleep_fn is not None else time.sleep

    def _headers(self, event: dict[str, Any], timestamp: str, body: bytes) -> dict[str, str]:
        return {
            "Content-Type": "application/json",
            "X-A05-Event-Id": str(event["event_id"]),
            "X-A05-Timestamp": timestamp,
            "X-A05-Signature": sign(self.secret, timestamp, body),
        }

    def deliver(self, event: dict[str, Any], url: str) -> dict[str, Any]:
        body = encode_event(event)
        max_attempts = max(1, int(self.config.get("webhook_max_attempts", 3)))
        backoff = float(self.config.get("webhook_backoff_seconds", 0.0))
        timeout = float(self.config.get("webhook_timeout_seconds", 2.0))
        attempts = 0
        last_error = "unknown"
        for attempt in range(1, max_attempts + 1):
            attempts = attempt
            timestamp = str(int(self.clock.now()))
            headers = self._headers(event, timestamp, body)
            try:
                with httpx.Client(transport=self.transport, timeout=timeout) as client:
                    response = client.post(url, content=body, headers=headers)
                if 200 <= response.status_code < 300:
                    return {
                        "status": "delivered",
                        "attempts": attempts,
                        "status_code": response.status_code,
                    }
                last_error = f"http_{response.status_code}"
            except httpx.HTTPError:
                last_error = "transport_error"
            if attempt < max_attempts and backoff > 0:
                self.sleep_fn(backoff * (2 ** (attempt - 1)))
        return {"status": "failed", "attempts": attempts, "error": last_error}


class WebhookReceiver:
    """本地教学接收器：验签 + 时间戳窗口 + 按 event_id 幂等去重。"""

    def __init__(self, secret: str, clock: Any, tolerance_seconds: float = 300.0) -> None:
        self.secret = secret
        self.clock = clock
        self.tolerance_seconds = float(tolerance_seconds)
        self.processed: set[str] = set()

    def verify(self, headers: dict[str, str], body: bytes) -> tuple[bool, str]:
        normalized = {key.lower(): value for key, value in headers.items()}
        timestamp = normalized.get("x-a05-timestamp")
        signature = normalized.get("x-a05-signature")
        if not timestamp or not signature:
            return False, "missing_headers"
        try:
            ts_value = int(timestamp)
        except ValueError:
            return False, "invalid_timestamp"
        if abs(float(self.clock.now()) - float(ts_value)) > self.tolerance_seconds:
            return False, "timestamp_expired"
        expected = sign(self.secret, timestamp, body)
        if not hmac.compare_digest(signature, expected):
            return False, "bad_signature"
        try:
            event = json.loads(body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return False, "bad_json"
        if not isinstance(event, dict):
            return False, "bad_event"
        event_id = event.get("event_id")
        if not isinstance(event_id, str) or not event_id:
            return False, "bad_event"
        return True, "ok"

    def receive(self, headers: dict[str, str], body: bytes) -> dict[str, Any]:
        ok, reason = self.verify(headers, body)
        if not ok:
            return {"status": 401, "reason": reason, "duplicate": False}
        event = json.loads(body.decode("utf-8"))
        event_id = str(event["event_id"])
        if event_id in self.processed:
            return {"status": 200, "reason": "ok", "duplicate": True}
        self.processed.add(event_id)
        return {"status": 200, "reason": "ok", "duplicate": False}
