"""b04 训练-服务一致性检查：离线批量值 vs 在线增量/在线存储值的对比。

合成演示/测试夹具，不是数据集；不用于业务读数/不进入案例圣经。
只做同一特征定义的离线批量值 vs 在线增量/在线存储值对比、偏差注入与修复复验；
不覆盖 PSI、分布漂移监控与完整告警体系（留后续章）。
"""

from __future__ import annotations

from typing import Any, Sequence

from features import Query, offline_snapshots, streaming_snapshots
from registry import FeatureRegistry


def compare_snapshots(
    offline_rows: Sequence[dict[str, int | float]],
    online_rows: Sequence[dict[str, int | float]],
) -> dict[str, Any]:
    """逐条逐特征比较离线与在线值；返回检查数、一致数、一致率与不一致样例。"""
    if len(offline_rows) != len(online_rows):
        raise ValueError("离线与在线快照条数不一致")
    if not offline_rows:
        raise ValueError("没有可比较的查询")
    total = 0
    mismatches: list[dict[str, Any]] = []
    for idx, (off_row, on_row) in enumerate(zip(offline_rows, online_rows)):
        keys = sorted(set(off_row) | set(on_row))
        for key in keys:
            total += 1
            off_val = off_row.get(key)
            on_val = on_row.get(key)
            if off_val != on_val:
                mismatches.append(
                    {
                        "row": idx,
                        "feature": key,
                        "offline": off_val,
                        "online": on_val,
                    }
                )
    consistent = total - len(mismatches)
    return {
        "checks": total,
        "consistent": consistent,
        "mismatches_count": len(mismatches),
        "consistency_rate": consistent / total if total else None,
        "mismatches": mismatches[:20],
        "mismatch_samples_truncated": len(mismatches) > 20,
    }


def check_consistency(
    registry: FeatureRegistry,
    events: Sequence[dict[str, Any]],
    queries: Sequence[Query],
    *,
    offline_skew: str = "none",
    online_skew: str = "none",
) -> dict[str, Any]:
    """按同一组查询对比离线批量与在线增量两条路径的特征值。"""
    offline_rows = offline_snapshots(registry, events, queries, skew=offline_skew)
    online_rows = streaming_snapshots(registry, events, queries, skew=online_skew)
    report = compare_snapshots(offline_rows, online_rows)
    report["offline_skew"] = offline_skew
    report["online_skew"] = online_skew
    report["n_queries"] = len(queries)
    return report


def make_queries(samples: Sequence[dict[str, Any]]) -> list[Query]:
    """从合成样本表生成特征查询（用户、商品与样本时点）。"""
    return [
        Query(user_id=str(row["user_id"]), item_id=str(row["item_id"]), t=int(row["sample_time"])) for row in samples
    ]
