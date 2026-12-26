"""发布门禁与回滚检查。

读发布清单夹具（版本、构建标识、配置键、密钥引用、健康检查、日志字段、回滚版本、
回归门禁引用、复现清单引用、存储迁移步骤），按契约判定 pass/fail/skip。
模拟一次失败发布时，把 release 清单换成带缺陷的夹具或注入参数，门禁应 fail 且非零退出。
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from common import (
    check,
    compile_patterns,
    load_json,
    report,
    require_keys,
    require_section,
    skipped,
)


def _release_rules(contract: dict[str, Any]) -> dict[str, Any]:
    sec = require_section(contract, "release")
    require_keys(
        sec,
        [
            "required_fields",
            "required_log_fields",
            "required_release_checks",
            "required_rollback_steps",
            "required_storage_steps",
            "forbidden_secret_patterns",
            "placeholder_values",
        ],
        "release",
    )
    return sec


def _missing_fields(release: dict[str, Any], required: list[str]) -> list[str]:
    missing: list[str] = []
    for field in required:
        if field not in release or release[field] in (None, "", [], {}):
            missing.append(field)
    return missing


def run_release(release_path: str | Path, contract: dict[str, Any]) -> dict[str, Any]:
    rules = _release_rules(contract)
    release = load_json(release_path, "发布清单")
    placeholders = [str(v) for v in rules["placeholder_values"]]
    checks: list[dict[str, Any]] = []

    # 1. 必填字段
    missing = _missing_fields(release, [str(f) for f in rules["required_fields"]])
    if missing:
        checks.append(check("fail", "required_fields", detail=f"发布清单缺少字段：{', '.join(missing)}"))
    else:
        checks.append(check("pass", "required_fields", detail="发布清单必填字段齐全"))

    # 2. 版本与构建标识一致
    version = release.get("version")
    build = release.get("build_id")
    if not version or not build:
        checks.append(check("fail", "version_build", detail="缺少 version 或 build_id，无法定位回滚目标"))
    elif not isinstance(version, str) or not isinstance(build, str):
        checks.append(check("fail", "version_build", detail="version 与 build_id 必须是字符串"))
    elif version in placeholders or build in placeholders:
        checks.append(check("fail", "version_build", detail="version 或 build_id 仍是占位值"))
    elif build.startswith("latest") or build.endswith(":latest") or build == "latest":
        checks.append(check("fail", "version_build", detail=f"build_id={build!r} 使用了不可回滚的 latest"))
    else:
        checks.append(check("pass", "version_build", detail=f"version={version} build_id={build}"))

    # 3. 密钥/敏感信息扫描
    patterns = compile_patterns(rules["forbidden_secret_patterns"], "release.forbidden_secret_patterns")
    hits: list[str] = []

    def scan(value: Any, path: str) -> None:
        if isinstance(value, str):
            for p in patterns:
                if p.search(value):
                    hits.append(f"{path} 命中 {p.pattern}")
        elif isinstance(value, dict):
            for k, v in value.items():
                scan(v, f"{path}.{k}" if path else str(k))
        elif isinstance(value, list):
            for i, v in enumerate(value):
                scan(v, f"{path}[{i}]")

    scan(release, "")
    if hits:
        checks.append(check("fail", "secret_leak", detail="；".join(hits)))
    else:
        checks.append(check("pass", "secret_leak", detail="发布清单未命中密钥样式"))

    # 4. 配置键与密钥引用：密钥只能引用，不能写值
    config_keys = release.get("config_keys")
    if not isinstance(config_keys, list) or not config_keys:
        checks.append(check("fail", "config_keys", detail="缺少 config_keys 列表"))
    else:
        checks.append(check("pass", "config_keys", detail=f"{len(config_keys)} 个配置键"))

    secret_refs = release.get("secret_refs")
    if not isinstance(secret_refs, list) or not secret_refs:
        checks.append(check("fail", "secret_refs", detail="缺少 secret_refs；部署时密钥注入无法审计"))
    else:
        bad_refs = [r for r in secret_refs if not isinstance(r, str) or r in placeholders or "=" in r]
        if bad_refs:
            checks.append(
                check(
                    "fail",
                    "secret_refs",
                    detail=f"密钥引用项疑似写了值或占位（已脱敏，不回显原值）：{len(bad_refs)} 项",
                )
            )
        else:
            checks.append(check("pass", "secret_refs", detail=f"{len(secret_refs)} 个密钥引用名"))

    # 5. 健康检查定义
    health = release.get("health_check")
    if not isinstance(health, dict):
        checks.append(check("fail", "health_check", detail="缺少 health_check 对象"))
    else:
        path = health.get("path")
        ok = isinstance(path, str) and path.startswith("/")
        if not ok:
            checks.append(check("fail", "health_check", detail=f"health_check.path={path!r} 非法"))
        elif "expected_status" in health and health["expected_status"] != 200:
            checks.append(
                check("fail", "health_check", detail=f"expected_status={health['expected_status']!r} 应为 200")
            )
        else:
            checks.append(check("pass", "health_check", detail=f"path={path}"))

    # 6. 日志字段：至少包含契约要求
    log_fields = release.get("log_fields")
    required_log = [str(f) for f in rules["required_log_fields"]]
    if not isinstance(log_fields, list):
        checks.append(check("fail", "log_fields", detail="缺少 log_fields 列表"))
    else:
        lower = {str(f).lower() for f in log_fields}
        miss_log = [f for f in required_log if f.lower() not in lower]
        if miss_log:
            checks.append(check("fail", "log_fields", detail=f"日志字段缺少：{', '.join(miss_log)}"))
        else:
            checks.append(check("pass", "log_fields", detail="结构化日志字段齐全"))

    # 7. 回归门禁与复现清单引用
    gate_ref = release.get("regression_gate")
    repro_ref = release.get("repro_manifest")
    if not gate_ref or not repro_ref:
        checks.append(check("fail", "gate_and_repro_refs", detail="缺少 regression_gate 或 repro_manifest 引用"))
    else:
        checks.append(check("pass", "gate_and_repro_refs", detail="回归门禁与复现清单均有引用"))

    # 8. 发布前检查项列表
    release_checks = release.get("release_checks")
    required_checks = [str(c) for c in rules["required_release_checks"]]
    if not isinstance(release_checks, list):
        checks.append(check("fail", "release_checks", detail="缺少 release_checks 列表"))
    else:
        lower = {str(c).lower() for c in release_checks}
        miss_checks = [c for c in required_checks if c.lower() not in lower]
        if miss_checks:
            checks.append(check("fail", "release_checks", detail=f"发布前检查缺少：{', '.join(miss_checks)}"))
        else:
            checks.append(check("pass", "release_checks", detail="发布前检查项齐全"))

    # 9. 回归门禁结果（pass/fail/skip）：未提供或 skip 都视为未确认，阻断发布
    gate_status = release.get("regression_gate_status")
    if gate_status is None:
        checks.append(
            check("fail", "regression_gate_status", detail="发布清单未附回归门禁结果；门禁未确认不等于通过，阻断发布")
        )
    elif gate_status == "pass":
        checks.append(check("pass", "regression_gate_status", detail="回归门禁通过"))
    elif gate_status == "skip":
        checks.append(check("fail", "regression_gate_status", detail="回归门禁结果为 skip，未确认，阻断发布"))
    else:
        checks.append(check("fail", "regression_gate_status", detail=f"回归门禁结果为 {gate_status!r}，阻断发布"))

    # 10. 回滚清单
    rollback = release.get("rollback")
    required_rollback = [str(s) for s in rules["required_rollback_steps"]]
    if not isinstance(rollback, dict):
        checks.append(check("fail", "rollback", detail="缺少 rollback 对象；失败发布无法按版本恢复"))
    else:
        missing_rb = [s for s in required_rollback if s not in rollback or rollback[s] in (None, "", [])]
        if missing_rb:
            checks.append(check("fail", "rollback", detail=f"回滚清单缺少：{', '.join(missing_rb)}"))
        else:
            prev_version = rollback.get("previous_version")
            if prev_version == version:
                checks.append(check("fail", "rollback", detail="回滚版本与当前发布版本相同，无法真正回退"))
            elif prev_version in placeholders:
                checks.append(check("fail", "rollback", detail="回滚版本仍是占位值"))
            else:
                checks.append(check("pass", "rollback", detail=f"回滚到 {prev_version}"))

    # 11. 存储迁移步骤（可选段：发布清单声明 storage_migration 时才检查）
    if "storage_migration" not in release:
        checks.append(
            skipped("storage_migration", "发布清单未声明 storage_migration；若本次无存储变更可接受，有变更则需补")
        )
    else:
        storage = release.get("storage_migration")
        if not isinstance(storage, dict):
            checks.append(check("fail", "storage_migration", detail="storage_migration 不是对象"))
        else:
            required_steps = [str(s) for s in rules["required_storage_steps"]]
            missing_steps = [s for s in required_steps if s not in storage or storage[s] in (None, "", [], {})]
            if missing_steps:
                checks.append(
                    check("fail", "storage_migration", detail=f"存储迁移步骤缺少：{', '.join(missing_steps)}")
                )
            else:
                checks.append(check("pass", "storage_migration", detail="存储迁移步骤齐全"))

    return report("release", release_path, checks)
