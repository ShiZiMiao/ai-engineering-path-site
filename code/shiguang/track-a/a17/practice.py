"""A17 练习起点：4 个 TODO；tests/test_practice.py 在未实现时自动 skip，实现后按断言校验。

每个函数的输入输出格式写在 docstring 里；空输入也有明确约定。
只依赖标准库；这些是离线工程练习，不提供合规结论或发布决定。
"""

from __future__ import annotations

from typing import Any


def upload_violations(meta: dict[str, Any], policy: dict[str, Any]) -> list[str]:
    """TODO 1：按显式 policy 返回上传违规码列表（固定顺序，空列表表示通过）。

    meta 字段：`content_type`、`size_bytes`、`magic_type`、`filename`、`has_metadata`
    （清理后仍有残留元数据）、`scan_status`（`clean`/`pending`/`infected`）、
    `seller_object_count`、`age_days`。
    policy 字段：`allowed_types`、`max_bytes`、`max_objects_per_seller`、`retention_days`、
    `require_magic_match`、`forbid_metadata`、`require_clean_scan`。
    规则（与 object_store.upload_violations 同源）：
    - `content_type` 不在 `allowed_types` → `content_type_not_allowed`；
    - `size_bytes` 非正整数或超过 `max_bytes` → `size_exceeded`；
    - `require_magic_match` 为真且 `magic_type != content_type` → `magic_mismatch`；
    - `filename` 缺失、含 `/` 或 `\\` 或与净化后不同 → `bad_filename`；
    - `forbid_metadata` 为真且 `has_metadata` 为真 → `metadata_residual`；
    - `require_clean_scan` 为真：`scan_status == "pending"` 或非 `clean`/`infected` 的未知值 → `scan_pending`；
      `scan_status == "infected"` → `scan_infected`；
    - `max_objects_per_seller` 为真且 `seller_object_count >= max_objects_per_seller` → `quota_exceeded`；
    - `retention_days` 为真且 `age_days > retention_days` → `retention_expired`。
    返回顺序固定（见上）。缺省行为与 `object_store.upload_violations` 一致：
    `allowed_types` 缺省为 `["image/png", "image/jpeg", "image/webp"]`，`max_bytes` 缺省 0（任何正大小都超限），
    `require_magic_match`/`forbid_metadata`/`require_clean_scan` 缺省 True，`max_objects_per_seller` 与
    `retention_days` 缺省 0（不限制），`scan_status` 缺省 `pending`。
    """
    raise NotImplementedError("TODO 1: upload_violations")


def publish_decision(
    draft: dict[str, Any],
    actor: dict[str, Any],
    approval: dict[str, Any] | None,
) -> tuple[str, list[str]]:
    """TODO 2：判断草案能否发布，返回 (allowed/needs_review/denied, 原因列表)。

    规则（与 permissions.approval_decision 同源）：
    - `draft["risk_flags"]` 为空 → ("allowed", [])；
    - 有风险标记且 `approval` 为空 → ("needs_review", ["risk_flag_requires_review"])；
    - 有风险标记且有审批时，按顺序收集原因：
      `approval.get("decision") != "approve"` → `approval_not_approved`；
      `actor.get("role") != "reviewer"`，或 `approval.get("reviewer_role")` 存在且不是 `"reviewer"` →
      `approver_not_reviewer`（`reviewer_role` 缺省不再默认放行）；
      `approval.get("reviewer")` 不是非空字符串 → `missing_reviewer`；
      `approval.get("reason")` 不是非空字符串 → `missing_approval_reason`；
      审批人与 `approval.get("submitted_by")` 或 `approval.get("seller_id")` 相同非空 →
      `separation_of_duties_violation`；
      若 `actor.get("role") == "reviewer"` 且 `actor.get("id")` 不是非空字符串 → `missing_actor`；
    - 有任一原因 → "denied"，否则 → "allowed"。
    """
    raise NotImplementedError("TODO 2: publish_decision")


def verify_audit_chain(records: list[dict[str, Any]]) -> tuple[bool, int | None]:
    """TODO 3：校验审计哈希链，返回 (ok, first_bad_seq)。

    每条记录含 `seq`、`prev_hash`、`hash` 与若干业务字段；`hash` 是去掉 `hash` 键后，
    把其余全部字段用 `json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":"))`
    规范化成 JSON 的 SHA-256（与 `permissions.canonical_record` 一致；额外字段也参与哈希）；
    第一条 `prev_hash` 是 64 个 `"0"`；第 n 条 `seq` 应为 n、`prev_hash` 等于上一条 `hash`。
    规则：
    - 空列表 → (True, None)；
    - 逐条检查：`seq` 不是当前期望序号 → (False, 期望序号)；`prev_hash` 不等于上一条
      `hash`（或首条不等于全零串）→ (False, 期望序号)；`hash` 不等于重算值 → (False, 期望序号)；
    - 全部通过 → (True, None)。
    """
    raise NotImplementedError("TODO 3: verify_audit_chain")


def release_blockers(manifest: dict[str, Any]) -> list[str]:
    """TODO 4：按发布清单返回阻断原因列表（固定顺序，空列表表示可进入灰度）。

    必填版本指针（`version_pointers` 中非空字符串）：`assistant_version`、`prompt_version`、
    `rule_version`、`data_version`、`eval_set_version`、`compliance_record_version` 与
    上一版本 `previous_version`（七项齐全，缺任一即阻断；`previous_version` 同时也在
    `rollback_plan` 中检查）。
    规则（与 release_gate.release_blockers 同源，不含护栏参数）：
    - 任一必填指针缺失/空 → `missing_version_pointers`；
    - `expected_pointers` 中任一 `version_pointers` 同名键不相等 → `version_pointer_mismatch`；
    - `regression_gate_status != "pass"` → `regression_gate_not_pass`；
    - `compliance_recommendation != "all_ok_requires_human_gate"` → `compliance_not_ready`；
    - `approval` 的 `release_owner` 或 `reviewer` 非空字符串缺失 → `missing_approval`；
      两者相同 → `same_approver`；
    - `rollback_plan` 的 `previous_version`、`trigger`、`owner`、`steps` 任一缺失/为空 → `missing_rollback_plan`。
    返回顺序固定为：missing_version_pointers、version_pointer_mismatch、
    regression_gate_not_pass、compliance_not_ready、missing_approval、same_approver、
    missing_rollback_plan。
    """
    raise NotImplementedError("TODO 4: release_blockers")


__all__ = [
    "publish_decision",
    "release_blockers",
    "upload_violations",
    "verify_audit_chain",
]
