"""b08 稳定性与漂移：PSI、特征稳定性与模型漂移检查（ok / review_required / skip）。

合成夹具，不是数据集；不用于业务读数、不进入案例圣经。
PSI 公式在此处给一次：PSI = Σ(当前占比 − 基线占比) × ln(当前占比 ÷ 基线占比)；
空桶占比用 epsilon 平滑；样本量不足或标签未到时输出 skip 并给原因。
漂移只触发复核，不直接判退化或重训；监控平台、告警、SLO、事故复盘留监控与 MLOps 章节。
"""

from __future__ import annotations

from typing import Any, Sequence

from metrics import psi

PSI_THRESHOLD = 0.1
PSI_REVIEW_THRESHOLD = 0.25
MIN_SAMPLES = 20
EMPTY_BIN_EPSILON = 1e-6
# 数值特征的教学分箱边界（固定边界，基线段与当前段共用）。不是平台分箱。
NUMERIC_EDGES: dict[str, list[float]] = {
    "account_age_days": [300.0, 600.0, 900.0],
    "events_10m": [1.0, 4.0, 8.0],
}
SCORE_EDGES = [0.2, 0.4, 0.6, 0.8]


def _bin_labels(accounts: list[dict[str, Any]], key: str) -> list[int]:
    """按固定边界把账户属性分箱：is_new 两箱，数值特征按 NUMERIC_EDGES 切分。"""
    if key == "is_new":
        return [int(account.get("is_new", 0)) for account in accounts]
    edges = NUMERIC_EDGES.get(key, [])
    if not edges:
        raise ValueError(f"未知的稳定性特征：{key}")
    labels: list[int] = []
    for account in accounts:
        value = float(account.get(key, 0.0))
        bucket = 0
        while bucket < len(edges) and value >= edges[bucket]:
            bucket += 1
        labels.append(bucket)
    return labels


def psi_check(
    baseline_accounts: list[dict[str, Any]],
    current_accounts: list[dict[str, Any]],
    key: str = "is_new",
    min_samples: int = MIN_SAMPLES,
) -> dict[str, Any]:
    """基线段 vs 当前段的特征 PSI 检查；样本不足 skip 并给原因。"""
    if len(baseline_accounts) < min_samples or len(current_accounts) < min_samples:
        return {
            "feature": key,
            "status": "skip",
            "reason": f"样本不足（基线 {len(baseline_accounts)} / 当前 {len(current_accounts)}，最小 {min_samples}）",
            "psi": None,
        }
    base_bins = _bin_labels(baseline_accounts, key)
    curr_bins = _bin_labels(current_accounts, key)
    n_bins = max(max(base_bins), max(curr_bins)) + 1
    base_counts = [base_bins.count(bucket) for bucket in range(n_bins)]
    curr_counts = [curr_bins.count(bucket) for bucket in range(n_bins)]
    result = psi(base_counts, curr_counts, epsilon=EMPTY_BIN_EPSILON)
    return _status_payload(key, result, base_counts, curr_counts)


def _status_payload(
    key: str,
    result: dict[str, Any],
    base_counts: list[int],
    curr_counts: list[int],
) -> dict[str, Any]:
    value = float(result["psi"])
    if value >= PSI_REVIEW_THRESHOLD:
        status = "review_required"
        reason = f"PSI {value:.3f} ≥ 复核阈值 {PSI_REVIEW_THRESHOLD}，触发复核（不直接判退化）"
    elif value >= PSI_THRESHOLD:
        status = "review_required"
        reason = f"PSI {value:.3f} ≥ 关注阈值 {PSI_THRESHOLD}，触发复核"
    else:
        status = "ok"
        reason = f"PSI {value:.3f} < 关注阈值 {PSI_THRESHOLD}"
    return {
        "feature": key,
        "status": status,
        "reason": reason,
        "psi": round(value, 6),
        "baseline_counts": base_counts,
        "current_counts": curr_counts,
    }


def _score_bins(scores: Sequence[float], edges: Sequence[float]) -> list[int]:
    labels: list[int] = []
    for score in scores:
        value = float(score)
        bucket = 0
        while bucket < len(edges) and value >= float(edges[bucket]):
            bucket += 1
        labels.append(bucket)
    return labels


def score_drift_check(
    baseline_scores: Sequence[float],
    current_scores: Sequence[float],
    min_samples: int = MIN_SAMPLES,
) -> dict[str, Any]:
    """模型分数分布漂移：基线段 vs 当前段在固定等宽分箱 [0.2,0.4,0.6,0.8] 上的 PSI。"""
    if len(baseline_scores) < min_samples or len(current_scores) < min_samples:
        return {
            "feature": "model_score",
            "status": "skip",
            "reason": f"样本不足（基线 {len(baseline_scores)} / 当前 {len(current_scores)}，最小 {min_samples}）",
            "psi": None,
        }
    base_bins = _score_bins(baseline_scores, SCORE_EDGES)
    curr_bins = _score_bins(current_scores, SCORE_EDGES)
    n_bins = len(SCORE_EDGES) + 1
    base_counts = [base_bins.count(bucket) for bucket in range(n_bins)]
    curr_counts = [curr_bins.count(bucket) for bucket in range(n_bins)]
    result = psi(base_counts, curr_counts, epsilon=EMPTY_BIN_EPSILON)
    return _status_payload("model_score", result, base_counts, curr_counts)


def drift_report(
    baseline_accounts: list[dict[str, Any]],
    current_accounts: list[dict[str, Any]],
    labels_available: bool = True,
    baseline_scores: Sequence[float] | None = None,
    current_scores: Sequence[float] | None = None,
) -> dict[str, Any]:
    """特征稳定性 + 分数分布 + 漂移类别检查汇总。

    labels_available=False（标签未到）时整体输出 skip：仍然报告 PSI 供参考，但不据此判断
    模型是否退化；样本不足的特征单项为 skip。
    """
    feature_checks = [
        psi_check(baseline_accounts, current_accounts, key="is_new"),
        psi_check(baseline_accounts, current_accounts, key="account_age_days"),
        psi_check(baseline_accounts, current_accounts, key="events_10m"),
    ]
    if baseline_scores is not None and current_scores is not None:
        feature_checks.append(score_drift_check(baseline_scores, current_scores))
    statuses = [check["status"] for check in feature_checks]
    if not labels_available:
        overall = "skip"
        overall_reason = "标签未到：特征 PSI/分数分布只作复核参考，无法判断模型是否退化；不据此下结论"
    elif "review_required" in statuses:
        overall = "review_required"
        overall_reason = "至少一项 PSI 超阈值，触发复核（不直接判退化或重训）"
    elif all(status == "ok" for status in statuses):
        overall = "ok"
        overall_reason = "各特征 PSI 均低于关注阈值"
    else:
        overall = "skip"
        overall_reason = "部分检查样本不足被跳过，跳过不算通过；先积累样本"
    return {
        "overall": overall,
        "overall_reason": overall_reason,
        "labels_available": labels_available,
        "label_delay_note": "标签未到时整体输出 skip，只看代理指标；漂移只触发复核，不直接下结论",
        "drift_types": {
            "data_drift": "输入特征分布变化（PSI/特征稳定性）",
            "concept_drift": "输入到目标的关系变化（有标签后对比）",
            "label_drift": "标签定义或分布变化",
            "score_drift": "模型输出分数的分布变化（PSI）",
        },
        "features": feature_checks,
    }
