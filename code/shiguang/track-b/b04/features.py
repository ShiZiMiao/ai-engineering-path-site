"""b04 特征计算：同一组注册表定义的两条路径（离线批量 + 在线增量）。

合成演示/测试夹具，不是数据集；不用于业务读数/不进入案例圣经。
窗口语义统一为半开区间 (t - window_seconds, t]：只含样本时点 t 及之前、
且在回看窗口内的数据；事件时间 <= t 且 > t - window。
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import Any, Iterable, Sequence

from registry import FeatureDefinition, FeatureRegistry

ALLOWED_SKEWS = ("none", "window", "default", "timezone")


@dataclass(frozen=True)
class Query:
    """一次特征查询：用户、商品与样本时点（合成演示/测试夹具）。"""

    user_id: str
    item_id: str
    t: int


def _entity_id(defn: FeatureDefinition, query: Query) -> str:
    return query.user_id if defn.entity == "user" else query.item_id


def _event_entity_id(defn: FeatureDefinition, event: dict[str, Any]) -> str:
    return str(event["user_id"]) if defn.entity == "user" else str(event["item_id"])


def _event_matches(defn: FeatureDefinition, event: dict[str, Any], entity_id: str) -> bool:
    return _event_entity_id(defn, event) == entity_id and str(event["event_type"]) in defn.event_types


def _cast(defn: FeatureDefinition, count: int) -> int | float:
    if defn.value_type == "int":
        return int(count)
    return float(count)


def _check_skew(skew: str) -> None:
    if skew not in ALLOWED_SKEWS:
        raise ValueError(f"未知 skew：{skew}")


def _effective_window(defn: FeatureDefinition, skew: str) -> int:
    """偏差注入 window：把窗口错设为两倍。"""
    return defn.window_seconds * 2 if skew == "window" else defn.window_seconds


def _effective_time(t: int, skew: str) -> int:
    """偏差注入 timezone：把样本时点按 +1 小时时区错移。"""
    return t + 3600 if skew == "timezone" else t


def _effective_value(defn: FeatureDefinition, count: int, skew: str) -> int | float:
    """偏差注入 default：缺失（计数为 0）时的默认值与在线不一致。"""
    if skew == "default" and count == 0:
        return _cast(defn, int(defn.default) + 1)
    return _cast(defn, count)


def offline_snapshots(
    registry: FeatureRegistry,
    events: Sequence[dict[str, Any]],
    queries: Sequence[Query],
    *,
    skew: str = "none",
) -> list[dict[str, int | float]]:
    """离线批量路径：对每条查询按事件时间窗口从历史事件聚合。

    skew 只用于教学偏差注入（none / window / default / timezone），默认 none。
    """
    _check_skew(skew)
    rows: list[dict[str, int | float]] = []
    for query in queries:
        values: dict[str, int | float] = {}
        for defn in registry.all():
            entity_id = _entity_id(defn, query)
            t_eff = _effective_time(query.t, skew)
            start = t_eff - _effective_window(defn, skew)
            count = 0
            for event in events:
                event_time = int(event["event_time"])
                if start < event_time <= t_eff and _event_matches(defn, event, entity_id):
                    count += 1
            values[defn.name] = _effective_value(defn, count, skew)
        rows.append(values)
    return rows


class StreamingFeatureComputer:
    """在线增量路径：按事件时间推进，维护各特征的窗口状态。

    advance_to(t) 只摄入 event_time <= t 的事件，并淘汰 <= t - window 的旧事件；
    不读取样本时点之后的数据。默认 skew="none" 与离线批量同口径。
    """

    def __init__(self, registry: FeatureRegistry, events: Iterable[dict[str, Any]], *, skew: str = "none") -> None:
        _check_skew(skew)
        self.registry = registry
        self.skew = skew
        self._events = sorted(
            (dict(event) for event in events),
            key=lambda row: (int(row["event_time"]), str(row["event_id"])),
        )
        self._idx = 0
        self._clock: int | None = None
        self._windows: dict[str, dict[str, deque[int]]] = {defn.name: {} for defn in registry.all()}

    def advance_to(self, t: int) -> None:
        t_eff = _effective_time(t, self.skew)
        if self._clock is not None and t_eff < self._clock:
            raise ValueError("在线特征时钟只能向前推进")
        self._clock = t_eff
        while self._idx < len(self._events) and int(self._events[self._idx]["event_time"]) <= t_eff:
            event = self._events[self._idx]
            event_time = int(event["event_time"])
            for defn in self.registry.all():
                if str(event["event_type"]) in defn.event_types:
                    entity_id = _event_entity_id(defn, event)
                    bucket = self._windows[defn.name].setdefault(entity_id, deque())
                    bucket.append(event_time)
            self._idx += 1
        for defn in self.registry.all():
            cutoff = t_eff - _effective_window(defn, self.skew)
            for bucket in self._windows[defn.name].values():
                while bucket and bucket[0] <= cutoff:
                    bucket.popleft()

    def features(self, user_id: str, item_id: str, t: int) -> dict[str, int | float]:
        """推进到 t 后返回实体特征值（只用 t 及之前、窗口内的事件）。"""
        self.advance_to(t)
        values: dict[str, int | float] = {}
        for defn in self.registry.all():
            entity_id = user_id if defn.entity == "user" else item_id
            bucket = self._windows[defn.name].get(entity_id)
            count = len(bucket) if bucket is not None else 0
            values[defn.name] = _effective_value(defn, count, self.skew)
        return values


def streaming_snapshots(
    registry: FeatureRegistry,
    events: Sequence[dict[str, Any]],
    queries: Sequence[Query],
    *,
    skew: str = "none",
) -> list[dict[str, int | float]]:
    """按查询时点排序推进在线增量计算，返回每条查询的特征快照（按输入顺序）。"""
    ordered = sorted(range(len(queries)), key=lambda i: (queries[i].t, queries[i].user_id, queries[i].item_id))
    computer = StreamingFeatureComputer(registry, events, skew=skew)
    results: list[dict[str, int | float] | None] = [None] * len(queries)
    for idx in ordered:
        query = queries[idx]
        results[idx] = computer.features(query.user_id, query.item_id, query.t)
    return [row for row in results if row is not None]


def feature_vector(registry: FeatureRegistry, values: dict[str, int | float], scale: float = 10.0) -> list[float]:
    """把特征快照转成固定顺序的数值向量（按注册表顺序），供最小模型使用。"""
    return [float(values[defn.name]) / scale for defn in registry.all()]
