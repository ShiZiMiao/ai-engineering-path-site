"""A5 本地限流：按主体/租户/路由的固定窗口计数（单进程内存实现）。

不是认证或授权的替代品；重启清零、多实例不共享；分布式限流只给 L3 地图。
"""

from __future__ import annotations

import math
from typing import Any

from fastapi import Depends, Request

from auth import get_current_principal
from config import Clock
from errors import AppError


class RateLimiter:
    def __init__(self, clock: Clock) -> None:
        self.clock = clock
        self._buckets: dict[str, dict[str, Any]] = {}

    def check(self, key: str, limit: int, window_seconds: int) -> tuple[bool, int]:
        limit_value = int(limit)
        window_value = int(window_seconds)
        if limit_value <= 0 or window_value <= 0:
            raise ValueError("限流配置必须为正整数")
        now = float(self.clock.now())
        window_start = int(now // window_value) * window_value
        bucket = self._buckets.get(key)
        if bucket is None or bucket["window_start"] != window_start:
            bucket = {"window_start": window_start, "count": 0}
            self._buckets[key] = bucket
        if bucket["count"] >= limit_value:
            retry_after = max(1, int(math.ceil(window_start + window_value - now)))
            return False, retry_after
        bucket["count"] += 1
        return True, 0

    def reset(self) -> None:
        self._buckets.clear()


def route_limit_spec(config: dict[str, Any], route_path: str) -> dict[str, int]:
    limits = config.get("rate_limits", {})
    spec = limits.get(route_path, limits.get("default", {"limit": 60, "window_seconds": 60}))
    return {"limit": int(spec["limit"]), "window_seconds": int(spec["window_seconds"])}


def enforce_rate_limit(
    request: Request,
    principal: dict[str, Any] = Depends(get_current_principal),
) -> dict[str, Any]:
    state = request.app.state.a05
    route = request.scope.get("route")
    route_path = str(getattr(route, "path", "<unmatched>"))
    spec = route_limit_spec(state.config, route_path)
    key = f"{principal['tenant_id']}:{principal['username']}:{route_path}"
    allowed, retry_after = state.rate_limiter.check(key, spec["limit"], spec["window_seconds"])
    if not allowed:
        raise AppError(
            429,
            "rate_limited",
            "请求过于频繁，请稍后重试",
            headers={"Retry-After": str(retry_after)},
        )
    return principal
