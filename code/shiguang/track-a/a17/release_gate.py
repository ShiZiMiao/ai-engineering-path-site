"""A17 发布门、确定性灰度分桶、护栏与回滚（只读上游字段，不重跑上游引擎）。

只读取发布清单夹具字段做校验：`regression_gate_status`、`compliance_recommendation`、
`eval_set_version`、`compliance_record_version` 及助手/提示/规则/数据版本；不 import、
不调用、不重跑 A12–A16 目录与脚本，不新增上游枚举名。

发布门口径：回归门只认 `pass`；合规建议只认 `all_ok_requires_human_gate` 且仍需人工审批；
`fail`/`skip`/`pending_confirmation`/`blocked`/`error`/缺失/未知一律阻断。
灰度是确定性分桶（教学构造），不是 A/B 实验；本模块不实现增长看板、曝光埋点。
输出为阻断原因列表，不输出“合规通过/允许上线”。
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

VERSION_POINTERS = (
    "assistant_version",
    "prompt_version",
    "rule_version",
    "data_version",
    "eval_set_version",
    "compliance_record_version",
    "previous_version",
)
APPROVAL_FIELDS = ("release_owner", "reviewer")
ROLLBACK_FIELDS = ("previous_version", "trigger", "owner", "steps")
GUARDRAIL_FIELDS = ("error_rate", "p95_ms", "cost_per_1000", "reject_rate")

BLOCKER_ORDER = (
    "missing_version_pointers",
    "version_pointer_mismatch",
    "regression_gate_not_pass",
    "compliance_not_ready",
    "missing_approval",
    "same_approver",
    "missing_rollback_plan",
    "guardrail_breached",
)


def has_required_pointers(manifest: dict[str, Any]) -> list[str]:
    missing: list[str] = []
    pointers = manifest.get("version_pointers") or {}
    for key in VERSION_POINTERS:
        value = pointers.get(key)
        if not isinstance(value, str) or not value.strip():
            missing.append(key)
    return missing


def pointer_mismatches(manifest: dict[str, Any]) -> list[str]:
    """`expected_pointers` 里的基线指针必须与候选清单一致；不一致说明基线漂移。"""
    pointers = manifest.get("version_pointers") or {}
    expected = manifest.get("expected_pointers") or {}
    mismatched: list[str] = []
    for key, value in expected.items():
        if key in VERSION_POINTERS and pointers.get(key) != value:
            mismatched.append(key)
    return mismatched


def release_blockers(manifest: dict[str, Any], guardrails_ok: bool = True) -> list[str]:
    """按固定顺序返回阻断原因列表；空列表表示可进入灰度（仍需人工执行与 A13 发布门）。"""
    blockers: list[str] = []
    if has_required_pointers(manifest):
        blockers.append("missing_version_pointers")
    if pointer_mismatches(manifest):
        blockers.append("version_pointer_mismatch")
    if manifest.get("regression_gate_status") != "pass":
        blockers.append("regression_gate_not_pass")
    if manifest.get("compliance_recommendation") != "all_ok_requires_human_gate":
        blockers.append("compliance_not_ready")
    approval = manifest.get("approval") or {}
    owner = approval.get("release_owner")
    reviewer = approval.get("reviewer")
    if not (isinstance(owner, str) and owner.strip() and isinstance(reviewer, str) and reviewer.strip()):
        blockers.append("missing_approval")
    elif owner == reviewer:
        blockers.append("same_approver")
    rollback = manifest.get("rollback_plan") or {}
    if any(not rollback.get(key) for key in ROLLBACK_FIELDS):
        blockers.append("missing_rollback_plan")
    if not guardrails_ok:
        blockers.append("guardrail_breached")
    return blockers


def bucket_of(version_id: str, seller_id: str) -> int:
    """确定性分桶：sha256("a17:"+version_id+":"+seller_id) 取模 100；同输入同结果。"""
    digest = hashlib.sha256(f"a17:{version_id}:{seller_id}".encode("utf-8")).hexdigest()
    return int(digest[:8], 16) % 100


def in_gray(version_id: str, seller_id: str, percent: int) -> bool:
    if percent <= 0:
        return False
    if percent >= 100:
        return True
    return bucket_of(version_id, seller_id) < percent


def gray_summary(version_id: str, seller_ids: list[str], percent: int) -> dict[str, Any]:
    included = [s for s in seller_ids if in_gray(version_id, s, percent)]
    return {
        "version_id": version_id,
        "percent": percent,
        "total": len(seller_ids),
        "in_gray": len(included),
        "bucket_rule": "sha256('a17:'+version_id+':'+seller_id) mod 100 < percent",
    }


def guardrail_breaches(observations: dict[str, Any], thresholds: dict[str, Any]) -> list[str]:
    """护栏判断：观测值超阈值返回固定顺序的护栏名列表。"""
    breaches: list[str] = []
    for name in GUARDRAIL_FIELDS:
        threshold = thresholds.get(name)
        value = observations.get(name)
        if threshold is None or value is None:
            continue
        if isinstance(value, (int, float)) and isinstance(threshold, (int, float)) and value > threshold:
            breaches.append(name)
    return breaches


def blocked_reason(blockers: list[str]) -> list[str]:
    return [b for b in BLOCKER_ORDER if b in blockers]


def evaluate_release(
    manifest: dict[str, Any],
    observations: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """离线发布门演练：检查清单、护栏与结论；返回阻断原因列表，不是发布决定。"""
    guardrails_ok = True
    breaches: list[str] = []
    if observations is not None:
        breaches = guardrail_breaches(observations.get("observed", {}), observations.get("thresholds", {}))
        guardrails_ok = not breaches
    blockers = release_blockers(manifest, guardrails_ok=guardrails_ok)
    status = "fail" if blockers else "ok"
    return {
        "status": status,
        "blockers": blocked_reason(blockers),
        "guardrail_breaches": breaches,
        "version_pointers": manifest.get("version_pointers"),
        "note": "离线发布门只读清单字段；阻断列表不是合规结论，可灰度也不是发布决定，仍需人工审批与 A13 发布门",
    }


def rollback_state(
    manifest: dict[str, Any],
    active_version: str | None = None,
    reason: str = "guardrail_breached",
) -> dict[str, Any]:
    """演练回滚：把活动版本指针切回上一版本，并返回应写入审计的事件。"""
    pointers = manifest.get("version_pointers") or {}
    previous = (manifest.get("rollback_plan") or {}).get("previous_version") or pointers.get("previous_version")
    current = active_version or pointers.get("assistant_version")
    if not previous or not current or previous == current:
        return {"status": "error", "error": "missing_rollback_target", "event": None}
    return {
        "status": "ok",
        "active_before": current,
        "active_after": previous,
        "reason": reason,
        "event": {
            "action": "rollback",
            "object": "release_pointer",
            "before": current,
            "after": previous,
            "reason": reason,
        },
    }


def load_manifest(path: Path | str) -> dict[str, Any]:
    target = Path(path)
    if not target.exists():
        raise FileNotFoundError(f"missing manifest: {target}")
    payload = json.loads(target.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("manifest must be a JSON object")
    return payload
