"""b04 样本时间旅行：as-of 联结（只看样本时点及之前）vs 最新快照联结（样本时点统一推到日志末尾）。

合成演示/测试夹具，不是数据集；不用于业务读数/不进入案例圣经。
"""

from __future__ import annotations

from typing import Any, Sequence

from features import Query, offline_snapshots
from registry import FeatureRegistry


def as_of_features(
    registry: FeatureRegistry,
    events: Sequence[dict[str, Any]],
    samples: Sequence[dict[str, Any]],
) -> list[dict[str, int | float]]:
    """按样本时点做 as-of 联结：只看样本时点及之前、且在回看窗口内的数据。"""
    queries = [
        Query(user_id=str(row["user_id"]), item_id=str(row["item_id"]), t=int(row["sample_time"])) for row in samples
    ]
    return offline_snapshots(registry, events, queries)


def naive_features(
    registry: FeatureRegistry,
    events: Sequence[dict[str, Any]],
    samples: Sequence[dict[str, Any]],
) -> list[dict[str, int | float]]:
    """最新快照联结：把样本时点统一推到日志末尾，按日志末尾取最新快照（仍套各自回看窗口）。"""
    if not events:
        return [{defn.name: defn.default for defn in registry.all()} for _ in samples]
    latest = max(int(row["event_time"]) for row in events)
    queries = [Query(user_id=str(row["user_id"]), item_id=str(row["item_id"]), t=latest) for row in samples]
    return offline_snapshots(registry, events, queries)


def _future_event_samples(
    events: Sequence[dict[str, Any]],
    samples: Sequence[dict[str, Any]],
) -> int:
    """统计有多少样本在其样本时点之后仍有同一用户的事件（存在可被误用的未来数据）。"""
    events_by_user: dict[str, list[int]] = {}
    for event in events:
        events_by_user.setdefault(str(event["user_id"]), []).append(int(event["event_time"]))
    count = 0
    for sample in samples:
        latest = max(events_by_user.get(str(sample["user_id"]), []), default=-1)
        if latest > int(sample["sample_time"]):
            count += 1
    return count


def leak_check(
    registry: FeatureRegistry,
    events: Sequence[dict[str, Any]],
    samples: Sequence[dict[str, Any]],
) -> dict[str, Any]:
    """输出 as-of 联结与最新快照联结的“未来数据”检查。

    - samples_with_future_events：样本时点之后用户仍有事件的样本数（最新快照联结会把它们计入）；
    - as_of_future_leaks：as-of 联结把样本时点之后的事件纳入聚合的条数（应为 0）；
    - naive_value_changed：as-of 与最新快照联结特征值不同的样本/特征格数。
    """
    as_of_rows = as_of_features(registry, events, samples)
    naive_rows = naive_features(registry, events, samples)

    events_by_user: dict[str, list[dict[str, Any]]] = {}
    for event in events:
        events_by_user.setdefault(str(event["user_id"]), []).append(event)

    as_of_future_leaks = 0
    naive_changed = 0
    for sample, as_of_row, naive_row in zip(samples, as_of_rows, naive_rows):
        sample_time = int(sample["sample_time"])
        user_events = events_by_user.get(str(sample["user_id"]), [])
        future_only = [event for event in user_events if int(event["event_time"]) > sample_time]
        if future_only:
            # 把全部事件截断到样本时点再算一次；若与 as-of 结果一致，说明 as-of 未使用未来事件
            truncated = [event for event in events if int(event["event_time"]) <= sample_time]
            if not truncated:
                truncated_row = {defn.name: defn.default for defn in registry.all()}
            else:
                truncated_row = as_of_features(registry, truncated, [sample])[0]
            if truncated_row != as_of_row:
                as_of_future_leaks += 1
        for key in as_of_row:
            if as_of_row[key] != naive_row.get(key):
                naive_changed += 1
    return {
        "n_samples": len(samples),
        "samples_with_future_events": _future_event_samples(events, samples),
        "as_of_future_leaks": as_of_future_leaks,
        "as_of_leak_free": as_of_future_leaks == 0,
        "naive_value_changed": naive_changed,
    }


def compare_feature_auc(
    registry: FeatureRegistry,
    events: Sequence[dict[str, Any]],
    samples: Sequence[dict[str, Any]],
    feature_name: str,
    roc_auc_fn: Any,
) -> dict[str, Any]:
    """用同一条特征在 as-of / 最新快照两种联结下算 ROC-AUC，看样本时间旅行造成的指标差异。

    roc_auc_fn 由调用方传入（只读复用公共评测包的 roc_auc_score），本模块不复制公式。
    """
    labels = [int(row["label"]) for row in samples]
    as_of_rows = as_of_features(registry, events, samples)
    naive_rows = naive_features(registry, events, samples)
    as_of_scores = [float(row[feature_name]) for row in as_of_rows]
    naive_scores = [float(row[feature_name]) for row in naive_rows]
    return {
        "feature": feature_name,
        "n_samples": len(samples),
        "positive_rate": sum(labels) / len(labels) if labels else None,
        "as_of_auc": roc_auc_fn(labels, as_of_scores),
        "naive_auc": roc_auc_fn(labels, naive_scores),
        "note": "构造演示的指标差异，不是平台/业务结论",
    }
