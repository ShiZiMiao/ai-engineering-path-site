"""配置与密钥检查：必需键、凭据引用、密钥扫描、.env.example 与可选环境值。

配置是配置，密钥是密钥：配置文件只放非敏感项与“密钥引用名”，
密钥值来自环境变量；.env.example 只列键名与占位值，不能提交真实值。
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from common import (
    CheckError,
    check,
    compile_patterns,
    is_placeholder,
    load_json,
    load_text,
    report,
    require_keys,
    require_section,
    scan_secret_patterns,
    skipped,
)


def parse_env_text(text: str) -> dict[str, str]:
    values: dict[str, str] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip()
    return values


def _secret_rules(contract: dict[str, Any]) -> tuple[list[Any], list[Any], list[str]]:
    sec = require_section(contract, "secrets")
    require_keys(sec, ["key_patterns", "value_patterns", "placeholders"], "secrets")
    key_patterns = compile_patterns(sec["key_patterns"], "secrets.key_patterns")
    value_patterns = compile_patterns(sec["value_patterns"], "secrets.value_patterns")
    placeholders = sec["placeholders"]
    if not isinstance(placeholders, list):
        raise CheckError("契约 secrets.placeholders 必须是列表")
    return key_patterns, value_patterns, [str(item) for item in placeholders]


def _config_keys_with_secret_values(
    value: Any,
    key_patterns: list[Any],
    placeholders: list[str],
    path: str = "",
    exempt_root: str = "credential_refs",
) -> list[str]:
    """找出密钥类字段名下直接放了非占位值的位置；credential_refs 容器只放引用名，豁免。"""
    hits: list[str] = []
    if isinstance(value, dict):
        for key, item in value.items():
            child = f"{path}.{key}" if path else str(key)
            if not path and key == exempt_root:
                continue
            if isinstance(item, str) and any(p.search(str(key)) for p in key_patterns):
                if not is_placeholder(item, placeholders):
                    hits.append(child)
            hits.extend(_config_keys_with_secret_values(item, key_patterns, placeholders, child, exempt_root))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            hits.extend(
                _config_keys_with_secret_values(item, key_patterns, placeholders, f"{path}[{index}]", exempt_root)
            )
    return hits


def run_config(
    config_path: str | Path,
    env_example_path: str | Path,
    env_values_path: str | Path | None,
    contract: dict[str, Any],
) -> dict[str, Any]:
    cfg_rules = require_section(contract, "config")
    require_keys(
        cfg_rules,
        [
            "required_keys",
            "required_credential_refs",
            "required_secret_keys",
            "ref_name_pattern",
        ],
        "config",
    )
    key_patterns, value_patterns, placeholders = _secret_rules(contract)
    config = load_json(config_path, "配置")
    env_example_text = load_text(env_example_path, ".env.example")
    checks: list[dict[str, Any]] = []

    # 1. 必需键
    required_keys = [str(k) for k in cfg_rules["required_keys"]]
    missing = [k for k in required_keys if k not in config or config[k] in (None, "")]
    if missing:
        checks.append(check("fail", "required_keys", detail=f"配置缺少必需键：{', '.join(missing)}"))
    else:
        checks.append(check("pass", "required_keys", detail=f"{len(required_keys)} 个必需键齐全"))

    # 2. 凭据引用：只允许引用名，不允许直接放值
    refs = config.get("credential_refs")
    if not isinstance(refs, dict):
        checks.append(check("fail", "credential_refs", detail="缺少 credential_refs 对象（密钥引用名）"))
    else:
        ref_pattern = str(cfg_rules["ref_name_pattern"])
        try:
            compiled = re.compile(ref_pattern)
        except re.error as exc:
            raise CheckError(f"契约 config.ref_name_pattern 无效：{ref_pattern!r}（{exc}）") from exc
        problems: list[str] = []
        for name in cfg_rules["required_credential_refs"]:
            ref_value = refs.get(name)
            if not isinstance(ref_value, str) or not ref_value:
                problems.append(f"缺少引用 {name}")
            elif not compiled.match(ref_value):
                problems.append(f"{name} 不是合法的环境变量引用名，疑似直接写了值（已脱敏，不回显原值）")
        extra_bad = [
            f"{key} 不是合法的环境变量引用名，疑似直接写了值（已脱敏，不回显原值）"
            for key, val in refs.items()
            if key not in cfg_rules["required_credential_refs"]
            and (not isinstance(val, str) or not compiled.match(val))
        ]
        problems.extend(extra_bad)
        if problems:
            checks.append(check("fail", "credential_refs", detail="；".join(problems)))
        else:
            checks.append(check("pass", "credential_refs", detail="密钥引用名齐全且格式合法"))

    # 3. 配置文件密钥扫描：值里不能出现明文密钥样式
    value_hits = scan_secret_patterns(config, value_patterns)
    key_hits = _config_keys_with_secret_values(config, key_patterns, placeholders)
    if value_hits or key_hits:
        detail = "；".join([*value_hits, *[f"密钥类字段含明文：{h}" for h in key_hits]])
        checks.append(check("fail", "secret_scan_config", detail=detail))
    else:
        checks.append(check("pass", "secret_scan_config", detail="配置文件未命中密钥样式"))

    # 4. 端口范围（若配置里有 listen_port）
    if "listen_port" in config:
        port = config.get("listen_port")
        if isinstance(port, bool) or not isinstance(port, int) or not 1 <= port <= 65535:
            checks.append(check("fail", "listen_port", detail=f"listen_port={port!r} 不是 1–65535 的整数"))
        else:
            checks.append(check("pass", "listen_port", detail=f"listen_port={port}"))

    # 5. .env.example：必需密钥键为占位值，其他键不命中密钥样式
    example = parse_env_text(env_example_text)
    example_problems: list[str] = []
    for key in cfg_rules["required_secret_keys"]:
        if key not in example:
            example_problems.append(f"缺少键名 {key}")
        elif not is_placeholder(example[key], placeholders):
            example_problems.append(f"{key} 的值不是占位值")
    example_hits = scan_secret_patterns(list(example.values()), value_patterns)
    for key, value in example.items():
        if key not in cfg_rules["required_secret_keys"] and not is_placeholder(value, placeholders) and value:
            if any(p.search(value) for p in value_patterns):
                example_problems.append(f"{key} 的值命中密钥样式")
    if example_hits or example_problems:
        checks.append(check("fail", "env_example", detail="；".join([*example_problems, *example_hits])))
    else:
        checks.append(check("pass", "env_example", detail="必需密钥键为占位值，其他键未命中密钥样式"))

    # 6. 环境值文件（可选）：缺文件显式 skip
    if env_values_path is None:
        checks.append(skipped("env_values", "未提供环境变量值文件（--env），跳过真实值检查"))
    else:
        values = parse_env_text(load_text(env_values_path, "环境变量值文件"))
        env_problems: list[str] = []
        for key in cfg_rules["required_secret_keys"]:
            value = values.get(key)
            if value is None or value == "":
                env_problems.append(f"缺少环境变量 {key}")
            elif is_placeholder(value, placeholders):
                env_problems.append(f"{key} 仍是占位值，未替换")
        if env_problems:
            checks.append(check("fail", "env_values", detail="；".join(env_problems)))
        else:
            checks.append(check("pass", "env_values", detail="必需环境变量均已设置且非占位值"))

    return report("config", config_path, checks)
