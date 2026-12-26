"""b04 特征定义与注册表：声明式登记、校验与查询。

合成演示/测试夹具，不是数据集；不用于业务读数/不进入案例圣经。
特征定义是离线批量与在线增量两条计算路径的唯一口径来源。
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Iterable

ALLOWED_ENTITIES = ("user", "item")
ALLOWED_VALUE_TYPES = ("int", "float")
ALLOWED_REFRESH = ("batch", "streaming")


@dataclass(frozen=True)
class FeatureDefinition:
    """一条特征定义：实体、窗口、事件类型、默认值、TTL、刷新方式与版本。"""

    name: str
    entity: str
    value_type: str
    window_seconds: int
    event_types: tuple[str, ...]
    default: float
    ttl_seconds: int
    refresh: str
    version: str
    owner: str

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["event_types"] = list(self.event_types)
        return payload


class FeatureRegistry:
    """特征注册表：名称唯一；校验必填项、实体/类型/刷新枚举、窗口与 TTL 为正。"""

    def __init__(self) -> None:
        self._defs: dict[str, FeatureDefinition] = {}

    def register(self, defn: FeatureDefinition) -> None:
        if defn.name in self._defs:
            raise ValueError(f"特征重名：{defn.name}")
        self._defs[defn.name] = defn

    def get(self, name: str) -> FeatureDefinition:
        if name not in self._defs:
            raise KeyError(f"未登记的特征：{name}")
        return self._defs[name]

    def names(self) -> list[str]:
        return list(self._defs)

    def all(self) -> list[FeatureDefinition]:
        return [self._defs[name] for name in self._defs]

    def validate(self) -> list[str]:
        """返回校验问题列表；空列表表示通过。"""
        errors: list[str] = []
        for defn in self._defs.values():
            if not defn.name.strip():
                errors.append("特征名为空")
            if defn.entity not in ALLOWED_ENTITIES:
                errors.append(f"{defn.name}: entity={defn.entity} 不在 {ALLOWED_ENTITIES}")
            if defn.value_type not in ALLOWED_VALUE_TYPES:
                errors.append(f"{defn.name}: value_type={defn.value_type} 不在 {ALLOWED_VALUE_TYPES}")
            if defn.window_seconds <= 0:
                errors.append(f"{defn.name}: window_seconds 必须为正")
            if defn.ttl_seconds <= 0:
                errors.append(f"{defn.name}: ttl_seconds 必须为正")
            if defn.refresh not in ALLOWED_REFRESH:
                errors.append(f"{defn.name}: refresh={defn.refresh} 不在 {ALLOWED_REFRESH}")
            if not defn.event_types:
                errors.append(f"{defn.name}: event_types 不能为空")
            if not defn.version.strip() or not defn.owner.strip():
                errors.append(f"{defn.name}: version/owner 不能为空")
        return errors

    def summary(self) -> list[dict[str, Any]]:
        return [defn.to_dict() for defn in self.all()]


def default_registry() -> FeatureRegistry:
    """本章演示用的特征定义集合（合成演示/测试夹具，不是平台真实特征）。"""
    registry = FeatureRegistry()
    registry.register(
        FeatureDefinition(
            name="user_click_count_6h",
            entity="user",
            value_type="int",
            window_seconds=6 * 3600,
            event_types=("click",),
            default=0,
            ttl_seconds=12 * 3600,
            refresh="streaming",
            version="v1",
            owner="rec-team",
        )
    )
    registry.register(
        FeatureDefinition(
            name="user_event_count_24h",
            entity="user",
            value_type="int",
            window_seconds=24 * 3600,
            event_types=("click", "view"),
            default=0,
            ttl_seconds=24 * 3600,
            refresh="batch",
            version="v1",
            owner="rec-team",
        )
    )
    registry.register(
        FeatureDefinition(
            name="item_click_count_6h",
            entity="item",
            value_type="int",
            window_seconds=6 * 3600,
            event_types=("click",),
            default=0,
            ttl_seconds=12 * 3600,
            refresh="streaming",
            version="v1",
            owner="rec-team",
        )
    )
    return registry


def check_unique_names(definitions: Iterable[FeatureDefinition]) -> list[str]:
    names = [defn.name for defn in definitions]
    seen: set[str] = set()
    errors: list[str] = []
    for name in names:
        if name in seen:
            errors.append(f"特征重名：{name}")
        seen.add(name)
    return errors
