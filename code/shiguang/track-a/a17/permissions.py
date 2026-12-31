"""A17 权限、审批与审计：四类角色、对象归属、职责分离、审批原因与哈希链审计。

只做离线教学实现：角色与动作是教学构造，不是平台账号/权限系统；审计链用于演示
“追加写 + 哈希链”，不是法律证据或合规结论；不记录密钥/PII/原文。
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

ROLES = ("seller", "reviewer", "operator", "auditor")
ROLE_ACTIONS: dict[str, tuple[str, ...]] = {
    "seller": ("upload", "view_own_draft", "decide_own_draft", "request_publish"),
    "reviewer": ("view_risk_draft", "approve_risk", "reject_risk"),
    "operator": ("apply_release", "toggle_flag", "rollback", "export_audit"),
    "auditor": ("view_audit", "export_audit", "verify_audit"),
}
GENESIS_HASH = "0" * 64
AUDIT_FIELDS = (
    "seq",
    "actor",
    "role",
    "action",
    "object",
    "before",
    "after",
    "detail",
    "reason",
    "request_id",
    "trace_id",
    "prev_hash",
    "hash",
)


def can_perform(actor: dict[str, Any], action: str, owner: str | None = None) -> list[str]:
    """返回拒绝原因列表（固定顺序）；空列表表示允许。

    actor 字段：id、role；seller 的查看/决策/请求发布动作必须给出 owner 且等于 actor["id"]，
    省略 owner 一律按 `not_object_owner` 拒绝（不存在“默认放行”）。
    """
    reasons: list[str] = []
    role = actor.get("role")
    if role not in ROLES:
        reasons.append("unknown_role")
        return reasons
    actor_id = actor.get("id")
    if not isinstance(actor_id, str) or not actor_id.strip():
        reasons.append("missing_actor")
    if action not in ROLE_ACTIONS[role]:
        reasons.append("action_not_allowed_for_role")
    if role == "seller" and action in ("view_own_draft", "decide_own_draft", "request_publish"):
        if owner is None or owner != actor_id:
            reasons.append("not_object_owner")
    return reasons


def approval_decision(
    draft: dict[str, Any],
    actor: dict[str, Any],
    approval: dict[str, Any] | None,
) -> tuple[str, list[str]]:
    """校验风险复核审批；返回 (allowed/needs_review/denied, 原因列表)。

    规则：无风险标记 → allowed；有风险标记必须有通过的复核审批；
    审批操作者 `actor["role"]` 必须是 reviewer（否则 `approver_not_reviewer`），
    审批记录若带 `reviewer_role` 也必须为 reviewer；审批人不能是草案提交人（职责分离）、
    必须有非空原因与不同审核人，审批人 id 与 actor id 不能为空。
    """
    flags = draft.get("risk_flags") or []
    if not flags:
        return "allowed", []
    if not approval:
        return "needs_review", ["risk_flag_requires_review"]
    reasons: list[str] = []
    reviewer = approval.get("reviewer")
    approved_by_role = approval.get("reviewer_role")
    submitted_by = approval.get("submitted_by") or approval.get("seller_id")
    if approval.get("decision") != "approve":
        reasons.append("approval_not_approved")
    if actor.get("role") != "reviewer" or (approved_by_role is not None and approved_by_role != "reviewer"):
        reasons.append("approver_not_reviewer")
    if not isinstance(reviewer, str) or not reviewer.strip():
        reasons.append("missing_reviewer")
    if not isinstance(approval.get("reason"), str) or not approval.get("reason", "").strip():
        reasons.append("missing_approval_reason")
    if reviewer and submitted_by and reviewer == submitted_by:
        reasons.append("separation_of_duties_violation")
    if actor.get("role") == "reviewer":
        actor_id = actor.get("id")
        if not isinstance(actor_id, str) or not actor_id.strip():
            reasons.append("missing_actor")
    return ("denied" if reasons else "allowed"), reasons


def canonical_record(record: dict[str, Any]) -> str:
    """把整条记录（去掉 `hash` 键，含任何额外字段）按 sort_keys=True 规范化成 JSON。"""
    body = {k: v for k, v in record.items() if k != "hash"}
    return json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def compute_hash(record: dict[str, Any]) -> str:
    return hashlib.sha256(canonical_record(record).encode("utf-8")).hexdigest()


def verify_audit_chain(records: list[dict[str, Any]]) -> tuple[bool, int | None]:
    """校验哈希链与序号；返回 (ok, first_bad_seq)。空列表视为通过 (True, None)。"""
    prev = GENESIS_HASH
    for index, record in enumerate(records, start=1):
        expected_seq = index
        seq = record.get("seq")
        if seq != expected_seq:
            return False, expected_seq
        if record.get("prev_hash") != prev:
            return False, expected_seq
        if record.get("hash") != compute_hash(record):
            return False, expected_seq
        prev = record.get("hash", "")
    return True, None


class AuditLog:
    """追加写审计日志（jsonl）；每条记录带 seq 与 prev_hash，哈希链串联。"""

    def __init__(self, path: Path) -> None:
        self.path = Path(path)
        self.records: list[dict[str, Any]] = []
        if self.path.exists():
            for line in self.path.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    self.records.append(json.loads(line))

    def append(
        self,
        actor: dict[str, Any],
        action: str,
        obj: str,
        before: Any = None,
        after: Any = None,
        detail: str = "",
        reason: str = "",
        request_id: str = "",
        trace_id: str = "",
    ) -> dict[str, Any]:
        seq = len(self.records) + 1
        prev_hash = self.records[-1]["hash"] if self.records else GENESIS_HASH
        record: dict[str, Any] = {
            "seq": seq,
            "actor": actor.get("id", ""),
            "role": actor.get("role", ""),
            "action": action,
            "object": obj,
            "before": before,
            "after": after,
            "detail": detail,
            "reason": reason,
            "request_id": request_id,
            "trace_id": trace_id,
            "prev_hash": prev_hash,
        }
        record["hash"] = compute_hash(record)
        self.records.append(record)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")
        return record

    def verify(self) -> tuple[bool, int | None]:
        return verify_audit_chain(self.records)
