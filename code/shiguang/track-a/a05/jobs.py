"""A5 内存任务队列：202 长任务、状态机、重试退避、幂等键与 SSE 事件。

教学简化边界：任务/幂等记录/队列都在进程内内存，单进程、重启丢失、多实例不共享；
不接真实 Redis/消息队列/数据库；生产组件只给 L3 地图。
"""

from __future__ import annotations

import asyncio
import copy
import hashlib
import json
import logging
import time
import uuid
from collections import deque
from collections.abc import AsyncIterator, Callable
from typing import Any

from errors import AppError
from facts import PRODUCTS_BY_ID
from webhook import WebhookSender, build_event

job_logger = logging.getLogger("a05.job")
TERMINAL_STATUSES = {"succeeded", "failed"}
SUCCESS_RESULT_NOTE = "教学桩：转人工请求已记录（未写平台外部系统）"


def _fingerprint(item_id: str, reason: str, callback_url: str | None) -> str:
    payload = {"item_id": item_id, "reason": reason, "callback_url": callback_url}
    encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


class JobStore:
    """运行期内存状态：jobs、幂等记录与事件列表；字段属代码实现设计，不是案例 schema。"""

    def __init__(self) -> None:
        self._jobs: dict[str, dict[str, Any]] = {}
        self._idempotency: dict[str, dict[str, Any]] = {}

    def create_job(
        self,
        job_id: str,
        tenant_id: str,
        username: str,
        item_id: str,
        reason: str,
        callback_url: str | None,
        fail_plan: dict[str, Any] | None,
        now: float,
        request_id: str | None = None,
    ) -> dict[str, Any]:
        timestamp = int(now)
        job: dict[str, Any] = {
            "job_id": job_id,
            "tenant_id": tenant_id,
            "username": username,
            "request_id": request_id,
            "item_id": item_id,
            "reason": reason,
            "callback_url": callback_url,
            "fail_plan": dict(fail_plan) if fail_plan else None,
            "status": "queued",
            "attempts": 0,
            "result": None,
            "error_code": None,
            "webhook_status": None,
            "created_at": timestamp,
            "updated_at": timestamp,
            "events": [
                {
                    "seq": 1,
                    "status": "queued",
                    "attempts": 0,
                    "at": timestamp,
                    "wait_ms": None,
                }
            ],
        }
        self._jobs[job_id] = job
        return copy.deepcopy(job)

    def raw_job(self, job_id: str) -> dict[str, Any] | None:
        return self._jobs.get(job_id)

    def get_job(self, job_id: str, tenant_id: str) -> dict[str, Any] | None:
        job = self._jobs.get(job_id)
        if job is None or job["tenant_id"] != tenant_id:
            return None
        return copy.deepcopy(job)

    def events(self, job_id: str, tenant_id: str) -> list[dict[str, Any]]:
        job = self._jobs.get(job_id)
        if job is None or job["tenant_id"] != tenant_id:
            return []
        return [dict(event) for event in job["events"]]

    def add_event(
        self,
        job_id: str,
        status: str,
        attempts: int,
        now: float,
        wait_ms: int | None = None,
    ) -> None:
        job = self._jobs[job_id]
        job["status"] = status
        job["attempts"] = attempts
        job["updated_at"] = int(now)
        seq = len(job["events"]) + 1
        job["events"].append(
            {
                "seq": seq,
                "status": status,
                "attempts": attempts,
                "at": int(now),
                "wait_ms": wait_ms,
            }
        )

    def set_result(self, job_id: str, result: dict[str, Any], now: float) -> None:
        job = self._jobs[job_id]
        job["result"] = result
        job["updated_at"] = int(now)

    def set_error(self, job_id: str, error_code: str, now: float) -> None:
        job = self._jobs[job_id]
        job["error_code"] = error_code
        job["updated_at"] = int(now)

    def set_webhook_status(self, job_id: str, status: str, now: float) -> None:
        job = self._jobs[job_id]
        job["webhook_status"] = status
        job["updated_at"] = int(now)

    def get_idempotency(self, key: str) -> dict[str, Any] | None:
        record = self._idempotency.get(key)
        return dict(record) if record else None

    def job_count(self) -> int:
        return len(self._jobs)

    def save_idempotency(self, key: str, fingerprint: str, job_id: str) -> None:
        self._idempotency[key] = {"fingerprint": fingerprint, "job_id": job_id}


class JobManager:
    def __init__(
        self,
        config: dict[str, Any],
        clock: Any,
        webhook_sender: WebhookSender,
        sleep_fn: Callable[[float], None] | None = None,
    ) -> None:
        self.config = config
        self.clock = clock
        self.webhook_sender = webhook_sender
        self.sleep_fn = sleep_fn
        self.store = JobStore()
        self.queue: deque[str] = deque()
        self.active_streams = 0
        self.closed_streams = 0
        # 服务端演示/测试钩子：仅代码内部设置，客户端不能通过请求体指定失败注入。
        self.pending_fail_plan: dict[str, Any] | None = None

    def create_escalation(
        self,
        principal: dict[str, Any],
        item_id: str,
        reason: str,
        callback_url: str | None,
        idempotency_key: str,
        fail_plan: dict[str, Any] | None = None,
        request_id: str | None = None,
    ) -> tuple[dict[str, Any], bool]:
        if item_id not in PRODUCTS_BY_ID:
            raise AppError(404, "not_found", "商品不存在")
        tenant_id = str(principal["tenant_id"])
        username = str(principal["username"])
        fingerprint = _fingerprint(item_id, reason, callback_url)
        scoped_key = f"{tenant_id}:{username}:POST /api/v1/escalations:{idempotency_key}"
        existing = self.store.get_idempotency(scoped_key)
        if existing is not None:
            if existing["fingerprint"] != fingerprint:
                raise AppError(
                    409,
                    "idempotency_conflict",
                    "同一 Idempotency-Key 对应了不同的请求体",
                )
            job = self.store.get_job(existing["job_id"], tenant_id)
            if job is None:  # pragma: no cover - 同一内存存储内不应发生
                raise AppError(404, "not_found", "任务不存在")
            return job, True
        plan = fail_plan if fail_plan is not None else self.pending_fail_plan
        self.pending_fail_plan = None
        job_id = f"job-{uuid.uuid4().hex[:12]}"
        job = self.store.create_job(
            job_id,
            tenant_id,
            username,
            item_id,
            reason,
            callback_url,
            plan,
            self.clock.now(),
            request_id=request_id,
        )
        self.store.save_idempotency(scoped_key, fingerprint, job_id)
        self.queue.append(job_id)
        job_logger.info(
            json.dumps(
                {
                    "event": "job.created",
                    "job_id": job_id,
                    "attempt": 0,
                    "request_id": request_id,
                    "tenant_id": tenant_id,
                    "status": "queued",
                    "wait_ms": None,
                },
                ensure_ascii=False,
                sort_keys=True,
            )
        )
        return job, False

    def process_available(self, max_jobs: int = 100) -> int:
        """由测试/命令驱动的确定性 worker：把队列里的任务处理到终态。"""
        processed = 0
        while self.queue and processed < max_jobs:
            job_id = self.queue.popleft()
            self.process_job(job_id)
            processed += 1
        return processed

    def _fail_plan_content(self, job: dict[str, Any], attempt: int) -> tuple[str, bool] | None:
        plan = job.get("fail_plan") or {}
        permanent = plan.get("permanent")
        if permanent:
            return str(permanent), False
        fail_times = int(plan.get("fail_times", 0))
        if attempt <= fail_times:
            return str(plan.get("error_code", "transient_error")), True
        return None

    def process_job(self, job_id: str) -> dict[str, Any] | None:
        job = self.store.raw_job(job_id)
        if job is None or job["status"] in TERMINAL_STATUSES:
            return None if job is None else copy.deepcopy(job)
        max_attempts = max(1, int(self.config.get("job_max_attempts", 3)))
        backoff = float(self.config.get("job_backoff_seconds", 1.0))
        request_id = job.get("request_id")
        while True:
            attempt = int(job["attempts"]) + 1
            self.store.add_event(job_id, "running", attempt, self.clock.now())
            self._log_attempt(job_id, request_id, attempt, "running", wait_ms=None)
            failure = self._fail_plan_content(job, attempt)
            if failure is None:
                result = {
                    "accepted": True,
                    "item_id": job["item_id"],
                    "note": SUCCESS_RESULT_NOTE,
                }
                self.store.set_result(job_id, result, self.clock.now())
                self.store.add_event(job_id, "succeeded", attempt, self.clock.now())
                self._log_attempt(job_id, request_id, attempt, "succeeded", wait_ms=None)
                self._deliver_webhook(job_id)
                return copy.deepcopy(self.store.raw_job(job_id) or job)
            error_code, retryable = failure
            if retryable and attempt < max_attempts:
                wait_seconds = backoff * (2 ** (attempt - 1))
                wait_ms = int(round(wait_seconds * 1000))
                self.store.add_event(
                    job_id,
                    "retrying",
                    attempt,
                    self.clock.now(),
                    wait_ms=wait_ms,
                )
                self._log_attempt(job_id, request_id, attempt, "retrying", wait_ms=wait_ms)
                if self.sleep_fn is not None and wait_seconds > 0:
                    self.sleep_fn(wait_seconds)
                continue
            self.store.set_error(job_id, error_code, self.clock.now())
            self.store.add_event(job_id, "failed", attempt, self.clock.now())
            self._log_attempt(job_id, request_id, attempt, "failed", wait_ms=None)
            self._deliver_webhook(job_id)
            return copy.deepcopy(self.store.raw_job(job_id) or job)

    def _log_attempt(
        self,
        job_id: str,
        request_id: str | None,
        attempt: int,
        status: str,
        wait_ms: int | None,
    ) -> None:
        job_logger.info(
            json.dumps(
                {
                    "event": "job.attempt",
                    "job_id": job_id,
                    "attempt": attempt,
                    "request_id": request_id,
                    "status": status,
                    "wait_ms": wait_ms,
                },
                ensure_ascii=False,
                sort_keys=True,
            )
        )

    def _deliver_webhook(self, job_id: str) -> None:
        job = self.store.raw_job(job_id)
        if job is None or not job.get("callback_url"):
            return
        event = build_event(job, self.clock.now())
        outcome = self.webhook_sender.deliver(event, str(job["callback_url"]))
        self.store.set_webhook_status(job_id, str(outcome["status"]), self.clock.now())

    async def event_stream(
        self,
        job_id: str,
        tenant_id: str,
        timeout_seconds: float,
        poll_interval: float,
    ) -> AsyncIterator[str]:
        job = self.store.get_job(job_id, tenant_id)
        if job is None:
            yield 'data: {"error": "not_found"}\n\n'
            return
        self.active_streams += 1
        try:
            sent = 0
            deadline = time.monotonic() + max(0.0, float(timeout_seconds))
            while True:
                events = self.store.events(job_id, tenant_id)
                while sent < len(events):
                    event = events[sent]
                    sent += 1
                    chunk = {
                        "job_id": job_id,
                        "request_id": job.get("request_id"),
                        "seq": event["seq"],
                        "status": event["status"],
                        "attempts": event["attempts"],
                    }
                    if event.get("wait_ms") is not None:
                        chunk["wait_ms"] = event["wait_ms"]
                    if event["status"] == "failed":
                        current = self.store.get_job(job_id, tenant_id) or {}
                        chunk["error_code"] = current.get("error_code")
                    yield f"data: {json.dumps(chunk, ensure_ascii=False)}\n\n"
                current = self.store.get_job(job_id, tenant_id)
                if current is None or current["status"] in TERMINAL_STATUSES:
                    break
                if time.monotonic() >= deadline:
                    break
                await asyncio.sleep(max(0.0, float(poll_interval)))
            yield "data: [DONE]\n\n"
        finally:
            self.active_streams -= 1
            self.closed_streams += 1
