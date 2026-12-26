"""A5 授权：角色到权限矩阵、permission 依赖与租户归属辅助。

认证回答“你是谁”（401）；授权回答“你能不能做这件事”（403）；
跨租户运行时资源统一按不存在处理（404，在 jobs/service 层完成）。
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from fastapi import Depends, Request

from auth import get_current_principal
from errors import AppError


def permission_set(config: dict[str, Any], role: str) -> set[str]:
    raw = config.get("roles", {}).get(role, [])
    return {str(item) for item in raw}


def has_permission(config: dict[str, Any], role: str, permission: str) -> bool:
    return permission in permission_set(config, role)


def require_permission(permission: str) -> Callable[..., dict[str, Any]]:
    def checker(
        request: Request,
        principal: dict[str, Any] = Depends(get_current_principal),
    ) -> dict[str, Any]:
        config = request.app.state.a05.config
        if not has_permission(config, str(principal["role"]), permission):
            raise AppError(403, "forbidden", "当前角色无权执行该操作")
        return principal

    return checker
