"""B14 练习起点：4 个 TODO；tests/test_b14.py 在未实现时自动 skip，实现后按断言校验。

每个函数的输入输出格式写在 docstring 里；空输入也有明确约定。
对照公共模块 compliance-risk 的输出口径，但只依赖标准库；这些是工程记录与离线校验练习，
不提供法律意见或合规结论。
"""

from __future__ import annotations

from typing import Any


def release_gate(stage_statuses: dict[str, str] | list[str]) -> str:
    """TODO 1：按六阶段 status 给出发布前建议档位。

    输入：六阶段 status 的映射（如 {"license": "ok", ...}）或列表；值取
    `ok`、`ok_with_skip`、`skip`、`fail`、`error`（映射按值判断，空映射/空列表也按 error 处理）。
    规则（与 release_compliance.py 的建议口径同源）：
    - 任一 `error` 或未知状态值 → "error"；
    - 任一 `fail` → "blocked"；
    - 任一 `ok_with_skip` 或 `skip` → "pending_confirmation"（跳过不算通过）；
    - 全部 `ok` → "all_ok_requires_human_gate"（工程自检通过≠合规结论，仍需人工与 B11 发布门）；
    - 其余（空输入）→ "error"。
    """
    raise NotImplementedError("TODO 1: release_gate")


def license_decision(item: dict[str, Any]) -> str:
    """TODO 2：按许可与授权链台账条目给出结论。

    输入：`item` 含 `license_status`（`verified`/`conditional`/`needs_review`/`unknown`/`prohibited`）、
    `allowed_uses`（非空字符串列表）与 `planned_uses`（字符串列表）。
    规则（与公共 license 口径同源）：
    - `prohibited` 或 `unknown` → "blocked"；
    - `needs_review` → "needs_review"；
    - `planned_uses` 中有任何用途不在 `allowed_uses` 内 → "blocked"；
    - 其余 → "allow"。
    约定：缺 `license_status` 或 `allowed_uses` 非非空列表时抛 ValueError；`planned_uses` 缺失按空列表处理。
    """
    raise NotImplementedError("TODO 2: license_decision")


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


def user_data_gaps(record: dict[str, Any]) -> list[str]:
    """TODO 4：按用户数据人工核对清单返回缺失/阻断项列表（空列表表示齐全）。

    输入：`record` 含 `collection_scope`、`retention`、`access_control`、
    `deidentification`、`authorization` 五个键。
    规则：缺键或值为空（None、空字符串）记为缺项；返回按下面固定顺序排列的缺项键名列表：
    collection_scope、retention、access_control、deidentification、authorization；
    全部齐全返回空列表；空字典返回全部五项。
    """
    raise NotImplementedError("TODO 4: user_data_gaps")


__all__ = [
    "license_decision",
    "release_gate",
    "risk_levels",
    "user_data_gaps",
]
