"""A15 练习起点：4 个 TODO；tests/test_practice.py 在未实现时自动 skip，实现后按断言校验。

每个函数的输入输出格式写在 docstring 里；空输入也有明确约定。
对照公共模块 monitoring-mlops 的检查口径，但不要求导入它（只依赖标准库）。
"""

from __future__ import annotations

from typing import Any

TRIAGE_MAP = {
    "missing_request_log": "id_and_sampling",
    "trace_broken": "propagation_and_parent",
    "metric_log_mismatch": "clock_window_sampling",
    "alert_storm": "rules_dedup_silence",
    "alert_missed": "threshold_window_observations",
    "no_recovery_notify": "recovery_notification",
    "rollback_still_alerting": "version_and_config",
    "drift_false_alarm_or_small_sample": "schema_window_samples_bins",
    "no_labels_quality_claim": "label_coverage_delay_proxy",
    "stale_cards": "version_linkage",
    "regression_skip_release": "regression_gate_not_pass",
}

VALID_COMPARATORS = {">", ">=", "<", "<="}
VALID_SEVERITIES = {"sev1", "sev2", "sev3", "info"}


def triage_a_symptom(symptom: str) -> str:
    """TODO 1：给一个 A 侧线上症状返回“首查方向”。

    输入：`symptom` 取下列十一值之一；输出：对应的首查方向名。

    映射：
    - "missing_request_log" → "id_and_sampling"（统一 request_id/trace_id 与采样）
    - "trace_broken" → "propagation_and_parent"（上下文传播与 parent_span_id）
    - "metric_log_mismatch" → "clock_window_sampling"（时钟、时区、窗口边界与采样）
    - "alert_storm" → "rules_dedup_silence"（重复规则、无 for、去重/静默）
    - "alert_missed" → "threshold_window_observations"（阈值、窗口、标签与观测缺失）
    - "no_recovery_notify" → "recovery_notification"（恢复条件与恢复通知）
    - "rollback_still_alerting" → "version_and_config"（版本与配置是否真正切回）
    - "drift_false_alarm_or_small_sample" → "schema_window_samples_bins"（上游 schema、窗口、样本量与分桶）
    - "no_labels_quality_claim" → "label_coverage_delay_proxy"（覆盖率、延迟与代理指标）
    - "stale_cards" → "version_linkage"（数据卡/模型卡版本与更新时间）
    - "regression_skip_release" → "regression_gate_not_pass"（回归门非 pass 一律阻断）

    约定：未知 symptom 抛 ValueError。
    """
    raise NotImplementedError("TODO 1: triage_a_symptom")


def alert_rule_gaps(rule: dict[str, Any]) -> list[str]:
    """TODO 2：按公共 alerts 规则要素检查缺项，返回缺项字段名列表（空列表表示齐全）。

    规则必需字段（与公共契约 alerts.required_rule_fields 一致）：
    rule_id、slo_id、indicator、comparator、threshold、window_s、for_s、
    severity、recovery_condition、runbook_ref。

    判定：
    - 字段缺失、为 None 或为空字符串 → 记为缺项（字段名本身）；
    - `threshold`/`for_s` 必须是数字且 >= 0，`window_s` 必须是数字且 > 0，否则记为缺项；
    - `comparator` 必须在 {>, >=, <, <=}，`severity` 必须在 {sev1, sev2, sev3, info}，
      否则记为缺项；
    - `recovery_condition` 必须是 dict，且含 comparator（允许的四个比较符）、
      threshold（数字）、for_s（数字且 >= 0）；缺哪个记 `recovery_condition.<键>`。
    返回顺序固定：先按必需字段顺序，再按 recovery_condition 的 comparator/threshold/for_s。
    """
    raise NotImplementedError("TODO 2: alert_rule_gaps")


def error_budget(slo_observation: dict[str, Any], target: float) -> dict[str, Any]:
    """TODO 3：按 SLO 观测与目标算错误预算。

    输入：`slo_observation` 含 `total`（总事件数）与 `bad`（坏事件数）；`target` 是 SLO 目标。
    公式（与公共 alerts 口径一致）：
    允许失败率 = 1 − target
    坏事件占比 = bad ÷ total
    消耗比例 = 坏事件占比 ÷ 允许失败率
    剩余比例 = 1 − 消耗比例
    返回字典：`bad_rate`、`allowed_bad_rate`、`error_budget_consumed`、
    `error_budget_remaining`、`budget_exhausted`（剩余 < 0 时为 True）；数值保留 6 位小数。

    约定：缺键、total <= 0、bad < 0 或 bad > total、或 target 不在 (0, 1) 时抛 ValueError。
    """
    raise NotImplementedError("TODO 3: error_budget")


def should_rollback_first(site: dict[str, Any]) -> str:
    """TODO 4：按现场条件判断先回滚止损还是先定位。

    输入：`site` 含三个布尔字段：
    - `impact_expanding`：影响是否仍在扩大；
    - `has_rollbackable_change`：是否有明确且可回滚的变更（最近发布、配置改动、降级版本）；
    - `clues_narrowed`：定位线索是否正在收窄；
    可选 `rollback_ready`（默认 True）：回滚是否已就绪。

    规则：
    - 若 `rollback_ready` 为 False → 返回 "locate_first"（回滚条件不满足，先定位）；
    - 否则若 `impact_expanding` 或 `has_rollbackable_change` 为 True → 返回 "rollback_first"；
    - 否则 → 返回 "locate_first"。
    约定：缺任一必需字段、或任一字段不是布尔值，抛 ValueError。
    """
    raise NotImplementedError("TODO 4: should_rollback_first")


__all__ = [
    "alert_rule_gaps",
    "error_budget",
    "should_rollback_first",
    "triage_a_symptom",
]
