"""C6 练习起点：4 个 TODO；tests/test_c06.py 在未实现时自动 skip，实现后按断言校验。

每个函数的输入输出格式写在 docstring 里；空输入也有明确约定。
这些是工程记录与离线校验练习，不提供法律意见或合规结论。
"""

from __future__ import annotations

from typing import Any


def license_decision(item: dict[str, Any]) -> str:
    """TODO 1：按许可与授权链台账条目给出结论。

    输入：`item` 含 `license_status`（`verified`/`conditional`/`needs_review`/`unknown`/`prohibited`）、
    `allowed_uses`（非空字符串列表）与 `planned_uses`（字符串列表）。
    规则（与公共 license 口径同源）：
    - `prohibited` 或 `unknown` → "blocked"；
    - `needs_review` → "needs_review"；
    - `planned_uses` 中有任何用途不在 `allowed_uses` 内 → "blocked"；
    - 其余 → "allow"。
    约定：缺 `license_status` 或 `allowed_uses` 非非空列表时抛 ValueError；`planned_uses` 缺失按空列表处理。
    """
    raise NotImplementedError("TODO 1: license_decision")


def label_missing_fields(item: dict[str, Any], policy: dict[str, bool]) -> list[str]:
    """TODO 2：按显式 `label_policy` 返回缺失的标识项列表。

    输入：`item` 含 `source_type`、`visible_label`（`{"present": bool, "text": str}`）、
    `metadata`（含 `ai_generated`/`content_id`/`source_type`）、`disclosure`、`record`（dict）。
    `policy` 含四个布尔开关：`requires_visible`、`requires_metadata`、`requires_disclosure`、`requires_record`。
    规则（与公共 label 口径同源）：
    - `source_type == "human"` → 返回空列表；
    - 开关为真且对应对象缺失/`present` 不为 True/缺非空 `text`（`metadata` 看 `ai_generated is True`、
      `content_id`/`source_type` 与条目一致；`record` 只要求是非空 dict）→ 对应项名加入列表；
    - 列表顺序固定：`visible_label`、`metadata`、`disclosure`、`record`。
    约定：`source_type` 缺失或 `policy` 缺任一开关时抛 ValueError。
    """
    raise NotImplementedError("TODO 2: label_missing_fields")


def risk_levels(item: dict[str, Any], scoring: dict[str, Any]) -> tuple[int, int, bool, bool]:
    """TODO 3：按显式 `scoring` 返回 (score, residual_score, is_high, residual_is_high)。

    输入：`item` 含 `likelihood`、`impact`、`residual_likelihood`、`residual_impact`（整数）；
    `scoring` 含 `high_threshold` 与 `residual_high_threshold`。
    公式（与公共 risk 口径一致）：score = likelihood * impact；
    residual_score = residual_likelihood * residual_impact；
    is_high = score >= high_threshold；residual_is_high = residual_score >= residual_high_threshold。
    约定：缺字段或分值不是整数时抛 ValueError；不内置任何默认阈值。
    """
    raise NotImplementedError("TODO 3: risk_levels")


def review_needs_action(item: dict[str, Any], cycle_date: str) -> list[str]:
    """TODO 4：按复核台账条目返回阻断原因列表（空列表表示通过或可跳过）。

    输入：`item` 含 `status`、`next_review_due`、`asset_version`、`evidence_ref`
    （含 `ref` 与 `version`）、`exception`（`None` 或含 `reason`/`compensating_control`/`approver`/`expires_at`）。
    `cycle_date` 为 `YYYY-MM-DD` 的复核日期。
    规则（与公共 review 口径同源）：
    - `next_review_due` 早于 `cycle_date` → 加 `"overdue"`；
    - `asset_version` 与 `evidence_ref.version` 不一致 → 加 `"version_mismatch"`；
    - `exception` 非 `None` 且 `reason`/`compensating_control`/`approver`/`expires_at` 中任一项缺失或为空字符串 → 加 `"exception_incomplete"`；
    - 其余不阻断。
    约定：缺 `asset_version` 或 `evidence_ref` 不是含 `version` 的对象时抛 ValueError；
    返回列表只含上述三种字符串，不重复。
    """
    raise NotImplementedError("TODO 4: review_needs_action")
