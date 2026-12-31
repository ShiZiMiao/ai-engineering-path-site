"""A4 脱敏审计：只记决策链与占位化摘要，不记原文 PII。

审计记录字段（layer/action/reason_code/tool/summary）是本地代码实现设计，
不是案例数据 schema；审计文件运行期生成并已进 .gitignore。
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from pii import redact_pii
from schemas import AuditRecord


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def make_record(
    thread_id: str,
    step: int,
    layer: str,
    action: str,
    reason_code: str,
    summary: str,
    tool: str | None = None,
) -> AuditRecord:
    return AuditRecord(
        thread_id=thread_id,
        step=step,
        layer=layer,
        action=action,
        reason_code=reason_code,
        tool=tool,
        summary=redact_pii(summary),
        created_at=_now_iso(),
    )


def append_jsonl(path: Path, records: list[AuditRecord]) -> None:
    """把审计记录追加到 jsonl（运行期文件，已进 .gitignore）。"""
    if not records:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record.model_dump(), ensure_ascii=False) + "\n")


def read_thread(path: Path, thread_id: str) -> list[AuditRecord]:
    """读取某个线程的审计记录（不存在文件返回空列表）。"""
    if not path.exists():
        return []
    rows: list[AuditRecord] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        data = json.loads(line)
        if data.get("thread_id") == thread_id:
            rows.append(AuditRecord.model_validate(data))
    return rows
