"""B13 练习起点：4 个 TODO；tests/test_b13.py 在未实现时自动 skip，实现后按断言校验。

每个函数的输入输出格式写在 docstring 里；空输入也有明确约定。
对照公共模块 monitoring-mlops 的输出口径，但只依赖标准库。
"""

from __future__ import annotations

from typing import Any


def triage_b_symptom(symptom: str) -> str:
    """TODO 1：给一个 B 侧线上症状返回“首查方向”。

    输入：`symptom` 取下列五值之一；输出：对应的首查方向。

    映射：
    - "feature_null_spike" → "data_quality_and_upstream"
    - "score_distribution_shift" → "drift_and_review"
    - "labels_not_arrived" → "delayed_labels_proxy_metric"
    - "gate_version_mismatch" → "version_pointers_and_gate"
    - "rollback_still_alerting" → "version_and_config"

    约定：未知 symptom 抛 ValueError。
    """
    raise NotImplementedError("TODO 1: triage_b_symptom")


def drift_review_action(feature_report: dict[str, Any], label_quality: dict[str, Any] | None) -> str:
    """TODO 2：按 drift 输出的特征报告与标签质量返回建议动作。

    输入：
    - `feature_report`：一条特征结果（含 `status`、`reason`），或缺失时传 `{}`；
    - `label_quality`：drift 的标签质量对象（含 `status`）；不传视为 `{"status": "skip"}`。

    规则：
    - 特征 `status` 为 `fail`（触发复核）→ 返回 "review_required"；
    - 特征 `status` 为 `skip`（样本不足）→ 返回 "collect_more_samples"；
    - 标签质量为 `skip` → 返回 "proxy_metric_only"；
    - 其他 → 返回 "observe"。
    """
    raise NotImplementedError("TODO 2: drift_review_action")


def version_pointers_consistent(bundle: dict[str, Any]) -> tuple[bool, list[str]]:
    """TODO 3：核对门禁夹具的版本指针是否齐全且一致。

    规则（与公共 `mlops_gate.py` 的版本关联/一致性口径同源）：
    - 需要 `version` 段，含 version_linkage_fields 的七个字段：
      data_version、model_version、eval_set_version、code_commit、seed、command、result_path；
      缺字段、空值或占位值（CHANGE_ME/REPLACE_ME/TBD/<empty>）都算不一致；`seed` 还必须是
      数字（非 bool 的 int/float），非数字字符串或布尔值都算不一致；
    - 需要 data_card、model_card、eval_gate、regression_gate、repro_manifest 五段；
    - data_card.data_version 与 model_card.data_version 等于 version.data_version；
    - model_card.model_version、eval_gate.model_version、regression_gate.model_version 等于
      version.model_version；
    - eval_gate.eval_set_version、regression_gate.eval_set_version 等于 version.eval_set_version；
    - repro_manifest 的 command、result_path、seed、code_commit、data_version 等于 version 对应字段；
    - 空字典返回 (False, [...]) 且原因非空；全部满足返回 (True, [])。
    """
    raise NotImplementedError("TODO 3: version_pointers_consistent")


def panel_gaps(panel: dict[str, Any]) -> list[str]:
    """TODO 4：按漂移与质量监控面板的必填列返回缺项列表。

    必填列（与正文面板一致）：
    feature_bins、null_rate_and_unseen、quantile_shift、output_proxy_metric、
    min_samples_threshold、threshold_source、trigger_action。

    规则：缺键或值为空（None、空字符串、空列表）记为缺项；返回按上面顺序排列的缺项键名列表；
    全部齐全返回空列表；空字典返回全部七项。
    """
    raise NotImplementedError("TODO 4: panel_gaps")


__all__ = [
    "drift_review_action",
    "panel_gaps",
    "triage_b_symptom",
    "version_pointers_consistent",
]
