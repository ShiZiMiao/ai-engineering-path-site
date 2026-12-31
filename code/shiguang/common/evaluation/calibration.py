"""校准检查：可靠性分箱与 ECE / Brier 的直觉性读数。

预测概率与标签（0/1）来自夹具；分箱数与角色来自契约 thresholds.n_bins 与角色映射。
fixtures/ 下全部是**测试夹具，不是数据集；不用于业务读数/不进入案例圣经**。
"""

from __future__ import annotations

from typing import Any, Sequence

from metrics import MetricError, require_column, require_role, require_threshold


def _parse_label(value: str, field_name: str, row_index: int) -> int:
    text = (value or "").strip()
    if text not in {"0", "1"}:
        raise MetricError(f"第 {row_index + 1} 行 {field_name}={value!r} 不是 0/1 标签")
    return int(text)


def _parse_probability(value: str, field_name: str, row_index: int) -> float:
    text = (value or "").strip()
    try:
        number = float(text)
    except ValueError as exc:
        raise MetricError(f"第 {row_index + 1} 行 {field_name}={value!r} 不是数值") from exc
    if not 0.0 <= number <= 1.0:
        raise MetricError(f"第 {row_index + 1} 行 {field_name}={value!r} 不在 [0, 1]，不能当预测概率分箱")
    return number


def calibration_report(rows: Sequence[dict[str, str]], contract: dict[str, Any]) -> dict[str, Any]:
    """等宽分箱的可靠性读数：每箱计数、平均预测概率、实际正例率、ECE 与 Brier。"""
    label_col = require_role(contract, "label_col")
    score_col = require_role(contract, "score_col")
    n_bins_raw = require_threshold(contract, "n_bins")
    n_bins = int(n_bins_raw)
    if n_bins <= 0:
        raise MetricError("thresholds.n_bins 必须是正整数")
    require_column(rows, label_col)
    require_column(rows, score_col)
    if not rows:
        raise MetricError("输入为空，无法计算校准读数")
    labels = [_parse_label(row.get(label_col, ""), label_col, i) for i, row in enumerate(rows)]
    scores = [_parse_probability(row.get(score_col, ""), score_col, i) for i, row in enumerate(rows)]
    n = len(labels)
    buckets: list[list[int]] = [[] for _ in range(n_bins)]
    for index, score in enumerate(scores):
        bucket = min(int(score * n_bins), n_bins - 1)
        buckets[bucket].append(index)
    bins: list[dict[str, Any]] = []
    empty_bins: list[int] = []
    ece = 0.0
    for bucket_index, indices in enumerate(buckets):
        bin_low = bucket_index / n_bins
        bin_high = (bucket_index + 1) / n_bins
        if not indices:
            empty_bins.append(bucket_index)
            bins.append(
                {
                    "bin": bucket_index,
                    "range_low": bin_low,
                    "range_high": bin_high,
                    "count": 0,
                    "mean_score": None,
                    "positive_rate": None,
                    "status": "skip",
                    "reason": "空箱：该区间内没有样本",
                }
            )
            continue
        mean_score = sum(scores[i] for i in indices) / len(indices)
        positive_rate = sum(labels[i] for i in indices) / len(indices)
        ece += len(indices) / n * abs(mean_score - positive_rate)
        bins.append(
            {
                "bin": bucket_index,
                "range_low": bin_low,
                "range_high": bin_high,
                "count": len(indices),
                "mean_score": mean_score,
                "positive_rate": positive_rate,
                "status": "ok",
            }
        )
    brier = sum((score - label) ** 2 for score, label in zip(scores, labels)) / n
    return {
        "status": "ok",
        "n": n,
        "n_bins": n_bins,
        "bins": bins,
        "empty_bins": empty_bins,
        "ece": ece,
        "brier": brier,
        "note": "ECE 按样本数加权箱内平均预测概率与实际正例率的绝对差；校准好不代表区分度好，仍需结合 P/R 与业务代价",
    }
