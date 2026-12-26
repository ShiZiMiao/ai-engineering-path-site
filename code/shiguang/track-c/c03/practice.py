"""C3 练习起点：4 个 TODO；tests/test_c03.py 在未实现时自动 skip，实现后按断言校验。

每个函数的输入输出格式写在 docstring 里；空输入也有明确约定。
"""

from __future__ import annotations

from typing import Any


def triage_layer(symptom: str) -> str:
    """TODO 1：给一个上线故障症状返回“先查哪一层”。

    输入：`symptom` 取下列六值之一；输出：对应的层次名。

    映射：
    - "service_down" → "process"（进程/服务）
    - "port_in_use" → "port"（端口）
    - "502" → "proxy_upstream"（反向代理 → 上游）
    - "cert_expired" → "tls"（反向代理/HTTPS、证书）
    - "old_process_still_running" → "version"（进程/端口，版本未切换）
    - "storage_migration_failed" → "storage"（存储）

    约定：未知 symptom 抛 ValueError。
    """
    raise NotImplementedError("TODO 1: triage_layer")


def can_release(release: dict[str, Any]) -> tuple[bool, list[str]]:
    """TODO 2：按发布清单返回 (是否可发布, 阻断原因列表)。

    规则（与公共模块 release 检查同口径的简化版）：
    - build_id 为 "latest" 或以 ":latest" 结尾 → 阻断；
    - regression_gate_status 不是 "pass" → 阻断；
    - rollback 缺 previous_version / previous_config_ref / data_plan 任一 → 阻断；
    - version 与 rollback.previous_version 相同 → 阻断；
    - 满足以上条件返回 (True, [])。
    空字典返回 (False, [...]) 且原因非空。
    """
    raise NotImplementedError("TODO 2: can_release")


def missing_storage_fields(plan: dict[str, Any]) -> list[str]:
    """TODO 3：返回存储切换检查单缺失的必填字段名，按固定顺序排列。

    必填字段顺序：source_engine、target_engine、connection、schema、migration、
    extensions、indexes、backup、verify、rollback、verified_on_real_instance。
    空字典返回全部 11 个字段名；值为 None/""/[]/{} 视为缺失。
    """
    raise NotImplementedError("TODO 3: missing_storage_fields")


def redact_log_fields(record: dict[str, Any]) -> dict[str, Any]:
    """TODO 4：返回脱敏后的日志记录，不修改输入。

    规则：键名含 password/secret/token/api_key（不区分大小写）的值替换为
    "<redacted>"；值为字符串且含 "sk-" 样式的也替换；其余字段保留。
    """
    raise NotImplementedError("TODO 4: redact_log_fields")
