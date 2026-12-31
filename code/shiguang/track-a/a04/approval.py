"""A4 人工审批状态（代码运行期逻辑；不是案例 schema）。

写工具先挂起等待人工；approve 后按幂等键只执行一次；reject 不执行。
审批角色只用固定标识，不写真实姓名/工号等个人信息。
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from policy import args_hash, idempotency_key
from schemas import ApprovalRecord

ACTOR = "human_reviewer"


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def make_approval_record(
    thread_id: str,
    tool: str,
    args: dict[str, Any],
    decision: str,
) -> ApprovalRecord:
    if decision not in ("approve", "reject"):
        raise ValueError(f"不支持的审批决定：{decision}")
    return ApprovalRecord(
        thread_id=thread_id,
        tool=tool,
        args_hash=args_hash(tool, args),
        idempotency_key=idempotency_key(thread_id, tool, args),
        decision=decision,  # type: ignore[arg-type]
        actor=ACTOR,
        created_at=_now_iso(),
    )


class ApprovalTracker:
    """记录已执行的写工具幂等键，保证“批准后只执行一次”。"""

    def __init__(self) -> None:
        self.executed_keys: set[str] = set()

    def already_executed(self, key: str) -> bool:
        return key in self.executed_keys

    def mark_executed(self, key: str) -> None:
        self.executed_keys.add(key)
