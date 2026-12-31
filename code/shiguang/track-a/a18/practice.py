"""A18 练习起点：4 个 TODO；tests/test_practice.py 在未实现时自动 skip，实现后按断言校验。

每个函数的输入输出格式写在 docstring 里；只依赖标准库；这些是离线工程练习，
不提供增长结论、业务读数或合规结论。
"""

from __future__ import annotations

from typing import Any


def validate_event(
    event: dict[str, Any],
    contract: dict[str, Any] | None = None,
) -> list[str]:
    """TODO 1：按埋点契约返回事件原因码列表（固定顺序，空列表表示通过）。

    事件名不在 `contract["events"]`（缺省用 `tracking.CONTRACT`）→ `unknown_event` 并立即返回；
    `schema_version` 不在 `allowed_versions` → `schema_version_unsupported`；
    任一 required 字段缺失或为 None → `missing_required_field`；
    required 与 optional 字段类型不符（`str` 须为非空字符串，`int` 须为 `type(v) is int`，排除 bool；optional 字段出现时才校验）→ `field_type_mismatch`；
    任一键名（小写）包含 `forbidden_fields` 中任一子串 → `forbidden_pii_field`；
    迟到：`processing_time - event_time > window_seconds` 或 `processing_time < event_time` → `late_outside_window`。
    返回顺序固定为：unknown_event → schema_version_unsupported → missing_required_field →
    field_type_mismatch → forbidden_pii_field → late_outside_window（与 tracking.validate_event 同源）。
    """
    raise NotImplementedError("TODO 1: validate_event")


def funnel_metrics(
    events: list[dict[str, Any]],
    spec: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """TODO 2：按漏斗规格返回计数、分母、比率、切片状态与“是否可下结论”。

    `spec` 缺省用 `metrics.FUNNEL_SPEC`；可含 `window_seconds`、`window_start`（按 `event_time` 过滤：
    `start <= event_time <= start + window_seconds`）、`min_slice`、`steps`（每步含 `step`/`event`/`unit`）。
    规则（与 metrics.funnel_metrics 同源）：
    - 每步按该步 `unit` 字段去重计数（只计非空字符串值）；
    - 首步分母 `denominator` 为首步去重数；
    - 后续步 `rate_from_first`：首步分母为 0 或为 0 步时返回 None，否则 `round(count / denominator, 4)`；
    - `slice_status`：`denominator >= min_slice` → `"ok"`，否则 `"insufficient_slice"`；
    - `conclusion_allowed = (slice_status == "ok")`；无数据不是 0，而是 `rate_from_first is None`。
    返回字典至少含：`denominator`、`steps`、`slice_status`、`conclusion_allowed`、`events_in_window`。
    """
    raise NotImplementedError("TODO 2: funnel_metrics")


def feedback_closure(
    records: list[dict[str, Any]],
    now: int | None = None,
) -> dict[str, Any]:
    """TODO 3：返回反馈闭环汇总（状态合法性、去重合并留痕与闭环率）。

    规则（与 feedback.closure_summary 同源；`now` 缺省用 `feedback.TEACHING_NOW`）：
    - 逐条用 `feedback.validate_feedback` 校验；不合法记录放 `invalid`（`{"feedback_id", "reasons"}`）；
    - 合法状态计数放 `by_status`（覆盖全部 7 个状态键，缺省 0）；
    - 终态 = `closed` / `wont_fix` / `duplicate`；`closure_rate = round(terminal_count / total, 4)`，
      空列表时 `closure_rate = None`（不是 0）；
    - 非终态全部保留在 `unclosed_ids`（按原顺序），不静默消失；
    - 处理中（`new`/`triaged`/`in_progress`）、校验合法且超过 `created_at + SLA` 的记录进 `overdue_open`（升序）；
    - `duplicate` 记录必须指向存在的另一条反馈（不能指向自己），否则记入 `merge_issues`；
      合法合并记入 `merged`（`{"feedback_id", "into", "reason"}`）；
    - `valid`：无 invalid 且无 merge_issues 时为 True。
    """
    raise NotImplementedError("TODO 3: feedback_closure")


def rollout_decision(
    quality_ok: bool,
    guardrail_obs: dict[str, Any] | None,
    thresholds: dict[str, float] | None,
    primary_ok: bool | None,
) -> tuple[str, list[str]]:
    """TODO 4：按固定顺序返回 (`expand`/`hold`/`rollback`, 原因码列表)。

    规则（与 rollout.rollout_decision 同源；阈值缺省用 `rollout.DEFAULT_THRESHOLDS`，
    护栏键序 `GUARDRAIL_KEYS = ("error_rate", "negative_feedback_rate", "p95_ms", "cost_per_1000", "reject_rate")`）：
    1. `quality_ok` 为假 → ("hold", ["data_quality_issue"])；
    2. 护栏观测缺失或非数值（`bool` 视为非法）→ ("hold", ["missing_guardrail_observation"] + ["missing:<键>", ...])；
    3. 任一护栏 `observed > threshold` → ("rollback", ["guardrail_breached:<键>", ...])（按键序）；
    4. `primary_ok is False` → ("hold", ["primary_metric_below_target"])；
    5. `primary_ok is None` → ("hold", ["insufficient_sample"])；
    6. 否则 → ("expand", [])。
    先查数据质量，再看护栏，再看主指标；命中即止。
    """
    raise NotImplementedError("TODO 4: rollout_decision")
