"""A16 练习起点：4 个 TODO；tests/test_practice.py 在未实现时自动 skip，实现后按断言校验。

每个函数的输入输出格式写在 docstring 里；空输入也有明确约定。
对照公共模块 compliance-risk 的输出口径，但只依赖标准库；这些是工程记录与离线校验练习，
不提供法律意见或合规结论。
"""

from __future__ import annotations

from typing import Any


def launch_recommendation(stage_statuses: dict[str, str] | list[str]) -> str:
    """TODO 1：按六阶段 status 给出上线前建议档位。

    输入：六阶段 status 的映射（如 {"license": "ok", ...}）或列表；值取
    `ok`、`ok_with_skip`、`skip`、`fail`、`error`（映射按值判断，空映射/空列表也按 error 处理）。
    规则（与 app_compliance.py 的建议口径同源）：
    - 任一 `error` 或未知状态值 → "error"；
    - 任一 `fail` → "blocked"；
    - 任一 `ok_with_skip` 或 `skip` → "pending_confirmation"（跳过不算通过）；
    - 全部 `ok` → "all_ok_requires_human_gate"（工程自检通过≠合规结论，仍需人工复核与 A13 发布门）；
    - 其余（空输入）→ "error"。
    """
    raise NotImplementedError("TODO 1: launch_recommendation")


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
    "label_missing_fields",
    "launch_recommendation",
    "risk_levels",
    "user_data_gaps",
]
