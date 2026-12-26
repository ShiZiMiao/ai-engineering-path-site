"""存储上线切换检查单：SQLite/本地文件 → PostgreSQL/pgvector 的配置契约校验。

只做通用清单与配置检查：连接串用引用、schema/迁移、扩展/索引、备份/恢复、验证查询、回滚。
不连接真实数据库、不安装 PostgreSQL、不执行迁移；不声称已完成切换。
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


def _storage_rules(contract: dict[str, Any]) -> dict[str, Any]:
    sec = require_section(contract, "storage")
    require_keys(
        sec,
        [
            "required_fields",
            "required_extensions",
            "required_sections",
            "required_index_groups",
            "required_verify_checks",
            "forbidden_value_patterns",
            "allowed_target_engines",
            "placeholder_values",
        ],
        "storage",
    )
    return sec


def run_storage(plan_path: str | Path, contract: dict[str, Any]) -> dict[str, Any]:
    rules = _storage_rules(contract)
    plan = load_json(plan_path, "存储切换检查单夹具")
    placeholders = [str(v) for v in rules["placeholder_values"]]
    checks: list[dict[str, Any]] = []

    # 1. 必填字段
    missing = [str(f) for f in rules["required_fields"] if f not in plan or plan[f] in (None, "", [], {})]
    if missing:
        checks.append(check("fail", "required_fields", detail=f"检查单缺少必填字段：{', '.join(missing)}"))
    else:
        checks.append(check("pass", "required_fields", detail="必填字段齐全"))

    # 2. 目标引擎
    target = plan.get("target_engine")
    allowed_engines = [str(e) for e in rules["allowed_target_engines"]]
    if target not in allowed_engines:
        checks.append(check("fail", "target_engine", detail=f"target_engine={target!r} 不在允许列表 {allowed_engines}"))
    else:
        checks.append(check("pass", "target_engine", detail=f"target_engine={target}"))

    # 3. 连接配置：必须是引用名，不能是明文连接串/口令
    patterns = compile_patterns(rules["forbidden_value_patterns"], "storage.forbidden_value_patterns")
    connection = plan.get("connection")
    if not isinstance(connection, dict):
        checks.append(check("fail", "connection", detail="缺少 connection 对象"))
    else:
        hits: list[str] = []
        for key, value in connection.items():
            if not isinstance(value, str):
                continue
            if any(p.search(value) for p in patterns):
                hits.append(f"connection.{key} 疑似明文连接信息")
            if value in placeholders and key in {"dsn_ref", "password_ref"}:
                hits.append(f"connection.{key} 仍是占位值")
            if key.endswith("_ref") and not value.startswith("env:"):
                hits.append(f"connection.{key}={value!r} 不是 env: 引用")
        for required_ref in ("dsn_ref", "password_ref"):
            if required_ref not in connection:
                hits.append(f"缺少 connection.{required_ref}")
        if hits:
            checks.append(check("fail", "connection_refs", detail="；".join(hits)))
        else:
            checks.append(check("pass", "connection_refs", detail="连接配置使用引用名"))

    # 4. 当前源 → 目标差异说明
    source = plan.get("source_engine")
    if not isinstance(source, str) or not source.strip():
        checks.append(check("fail", "source_engine", detail="缺少 source_engine"))
    elif source == target:
        checks.append(check("fail", "source_engine", detail="source_engine 与 target_engine 相同，不是切换检查单"))
    else:
        checks.append(check("pass", "source_engine", detail=f"source={source} → target={target}"))

    # 5. schema 与迁移
    schema = plan.get("schema")
    if not isinstance(schema, dict):
        checks.append(check("fail", "schema", detail="缺少 schema 对象"))
    else:
        tables = schema.get("tables")
        if not isinstance(tables, list) or not tables:
            checks.append(check("fail", "schema_tables", detail="schema.tables 为空"))
        else:
            checks.append(check("pass", "schema_tables", detail=f"{len(tables)} 张表"))

    migration = plan.get("migration")
    required_sections = [str(s) for s in rules["required_sections"]]
    if not isinstance(migration, dict):
        checks.append(check("fail", "migration", detail="缺少 migration 对象"))
    else:
        missing_sec = [s for s in required_sections if s not in migration or migration[s] in (None, "", {}, [])]
        if missing_sec:
            checks.append(check("fail", "migration", detail=f"迁移步骤缺少：{', '.join(missing_sec)}"))
        else:
            down = migration.get("down_steps")
            if not isinstance(down, list) or not down:
                checks.append(check("fail", "migration_down", detail="缺少 down_steps（回退迁移）"))
            else:
                checks.append(check("pass", "migration", detail="迁移含 up/down 与版本记录"))

    # 6. 扩展与索引
    extensions = plan.get("extensions")
    required_ext = [str(e) for e in rules["required_extensions"]]
    if not isinstance(extensions, list):
        checks.append(check("fail", "extensions", detail="缺少 extensions 列表"))
    else:
        lower = {str(e).lower() for e in extensions}
        miss_ext = [e for e in required_ext if e.lower() not in lower]
        if miss_ext:
            checks.append(check("fail", "extensions", detail=f"缺少扩展：{', '.join(miss_ext)}"))
        else:
            checks.append(check("pass", "extensions", detail=f"extensions={extensions}"))

    indexes = plan.get("indexes")
    required_index_groups = [str(g) for g in rules["required_index_groups"]]
    if not isinstance(indexes, list):
        checks.append(check("fail", "indexes", detail="缺少 indexes 列表"))
    else:
        covered: set[str] = set()
        for item in indexes:
            if isinstance(item, dict):
                # "column" 是索引列；"columns" 可列复合索引；其余字段只作说明。
                for key in ("column", "columns"):
                    value = item.get(key)
                    if isinstance(value, str):
                        covered.add(value.lower())
                    elif isinstance(value, list):
                        covered.update(str(v).lower() for v in value)
            elif isinstance(item, str):
                covered.add(item.lower())
        miss_idx = [g for g in required_index_groups if g.lower() not in covered]
        if miss_idx:
            checks.append(check("fail", "indexes", detail=f"索引未覆盖：{', '.join(miss_idx)}"))
        else:
            checks.append(check("pass", "indexes", detail="索引覆盖齐"))

    # 7. 备份与恢复
    backup = plan.get("backup")
    if not isinstance(backup, dict):
        checks.append(check("fail", "backup", detail="缺少 backup 对象"))
    else:
        problems = []
        if backup.get("before_migration") is not True:
            problems.append("未声明迁移前备份")
        if not backup.get("restore_command_ref"):
            problems.append("缺少恢复步骤引用")
        if not backup.get("verified"):
            problems.append("备份未验证可恢复")
        if problems:
            checks.append(check("fail", "backup", detail="；".join(problems)))
        else:
            checks.append(check("pass", "backup", detail="迁移前备份、恢复步骤与验证齐全"))

    # 8. 验证查询
    verify = plan.get("verify")
    required_verify = [str(v) for v in rules["required_verify_checks"]]
    if not isinstance(verify, list):
        checks.append(check("fail", "verify", detail="缺少 verify 列表"))
    else:
        lower = {str(v).lower() for v in verify}
        miss_verify = [v for v in required_verify if v.lower() not in lower]
        if miss_verify:
            checks.append(check("fail", "verify", detail=f"验证缺少：{', '.join(miss_verify)}"))
        else:
            checks.append(check("pass", "verify", detail="验证项齐全"))

    # 9. 回滚计划
    rollback = plan.get("rollback")
    if not isinstance(rollback, dict):
        checks.append(check("fail", "rollback", detail="缺少 rollback 对象"))
    else:
        issues = []
        if not rollback.get("trigger"):
            issues.append("缺少回滚触发条件")
        if rollback.get("keep_old_store") is not True:
            issues.append("未声明保留旧存储")
        if not rollback.get("switch_back_ref"):
            issues.append("缺少切回步骤引用")
        if not rollback.get("data_reconcile"):
            issues.append("缺少切换期间新增数据对账步骤")
        if issues:
            checks.append(check("fail", "rollback", detail="；".join(issues)))
        else:
            checks.append(check("pass", "rollback", detail="回滚条件、旧存储保留与对账齐全"))

    # 10. 未验证声明：本轮不连真实数据库，检查单必须如实标注
    if plan.get("verified_on_real_instance") is True:
        checks.append(
            skipped(
                "real_instance_flag",
                "夹具声明已在真实实例验证；本工具不连接真实数据库，无法核实，按未验证处理",
            )
        )
    elif plan.get("verified_on_real_instance") is False:
        checks.append(check("pass", "real_instance_flag", detail="已声明未在真实实例验证（符合离线检查口径）"))
    else:
        checks.append(skipped("real_instance_flag", "缺少 verified_on_real_instance，无法确认是否真实实例验证"))

    return report("storage", plan_path, checks)
