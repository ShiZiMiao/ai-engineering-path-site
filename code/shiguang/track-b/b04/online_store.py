"""b04 内存在线存储：KV + TTL + 缺失/过期回退 + 预测时特征快照日志。

合成演示/测试夹具，不是数据集；不用于业务读数/不进入案例圣经。
不接真实 KV、网络服务或数据库；只表达“在线存储 + 特征日志”的职责边界。
"""

from __future__ import annotations

from typing import Any

from registry import FeatureRegistry


class InMemoryOnlineStore:
    """内存在线存储：按实体保存最新特征值与写入时间；读取时按 TTL 判断过期。"""

    def __init__(self, registry: FeatureRegistry) -> None:
        self.registry = registry
        self._entries: dict[tuple[str, str], dict[str, Any]] = {}
        self._snapshots: dict[str, dict[str, Any]] = {}

    def put(
        self,
        entity_type: str,
        entity_id: str,
        values: dict[str, int | float],
        written_at: int,
    ) -> None:
        if entity_type not in ("user", "item"):
            raise ValueError(f"未知实体类型：{entity_type}")
        entry = self._entries.setdefault((entity_type, entity_id), {"values": {}, "written_at": written_at})
        entry["values"].update(values)
        entry["written_at"] = max(int(entry["written_at"]), int(written_at))

    def get(self, entity_type: str, entity_id: str, now: int) -> dict[str, Any]:
        """读取实体全部已登记特征；缺失或 TTL 过期都回退到定义里的默认值并标记。"""
        entry = self._entries.get((entity_type, entity_id))
        values: dict[str, int | float] = {}
        missing: list[str] = []
        expired: list[str] = []
        for defn in self.registry.all():
            if defn.entity != entity_type:
                continue
            if entry is None or defn.name not in entry["values"]:
                values[defn.name] = defn.default  # type: ignore[assignment]
                missing.append(defn.name)
                continue
            age = int(now) - int(entry["written_at"])
            if age > defn.ttl_seconds:
                values[defn.name] = defn.default  # type: ignore[assignment]
                expired.append(defn.name)
            else:
                values[defn.name] = entry["values"][defn.name]
        return {"values": values, "missing": missing, "expired": expired}

    def read_features(
        self,
        registry: FeatureRegistry,
        user_id: str,
        item_id: str,
        now: int,
    ) -> dict[str, int | float]:
        """按实体合并读取用户特征与商品特征，返回完整特征向量。"""
        user_part = self.get("user", user_id, now)
        item_part = self.get("item", item_id, now)
        merged: dict[str, int | float] = {}
        merged.update(user_part["values"])
        merged.update(item_part["values"])
        return {defn.name: merged[defn.name] for defn in registry.all()}

    def log_snapshot(
        self,
        sample_id: str,
        user_id: str,
        item_id: str,
        values: dict[str, int | float],
        at: int,
    ) -> None:
        """记录预测时特征快照；延迟标签回来时必须配这份快照，而不是重算当前特征。"""
        self._snapshots[sample_id] = {
            "sample_id": sample_id,
            "user_id": user_id,
            "item_id": item_id,
            "values": dict(values),
            "at": int(at),
        }

    def snapshot(self, sample_id: str) -> dict[str, Any]:
        if sample_id not in self._snapshots:
            raise KeyError(f"没有特征快照：{sample_id}")
        return self._snapshots[sample_id]

    def snapshot_ids(self) -> list[str]:
        return list(self._snapshots)


def write_from_computer(
    store: InMemoryOnlineStore,
    registry: FeatureRegistry,
    values: dict[str, int | float],
    user_id: str,
    item_id: str,
    at: int,
) -> None:
    """把一次在线特征计算结果按实体写入存储（只写各实体自己的特征）。"""
    user_values = {defn.name: values[defn.name] for defn in registry.all() if defn.entity == "user"}
    item_values = {defn.name: values[defn.name] for defn in registry.all() if defn.entity == "item"}
    if user_values:
        store.put("user", user_id, user_values, at)
    if item_values:
        store.put("item", item_id, item_values, at)


def read_stored_features(
    store: InMemoryOnlineStore,
    registry: FeatureRegistry,
    user_id: str,
    item_id: str,
    now: int,
) -> tuple[dict[str, int | float], dict[str, Any]]:
    """从在线存储读特征并返回（特征值, 元数据）；元数据含 missing / expired 标记。"""
    user_part = store.get("user", user_id, now)
    item_part = store.get("item", item_id, now)
    values: dict[str, int | float] = {}
    values.update(user_part["values"])
    values.update(item_part["values"])
    meta = {
        "missing": user_part["missing"] + item_part["missing"],
        "expired": user_part["expired"] + item_part["expired"],
    }
    return {defn.name: values[defn.name] for defn in registry.all()}, meta
