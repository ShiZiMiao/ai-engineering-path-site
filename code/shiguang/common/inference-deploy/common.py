"""inference-deploy 公共源共享工具：错误类型、JSON/CSV 读取、契约校验与报告格式。

全部输入为用户传入路径或 fixtures/ 下的测试夹具；夹具是测试夹具，不是数据集。
不联网、不调用推理引擎、不使用 GPU、不需要 API key。
"""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path
from typing import Any

FIXTURE_NOTICE = "测试夹具，不是数据集；不用于业务读数/不进入案例圣经"
EXAMPLE_PARAM_NOTICE = "示例参数，不是报价、不是实测；不进案例圣经、不作为业务读数/验收读数"


class CheckError(ValueError):
    """参数、输入文件或契约错误；CLI 退出码 2。"""


def load_json(path: str | Path, label: str) -> dict[str, Any]:
    p = Path(path)
    if not p.exists():
        raise CheckError(f"{label} 文件不存在：{p}")
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise CheckError(f"{label} 不是合法 JSON：{p}（{exc}）") from exc
    if not isinstance(data, dict):
        raise CheckError(f"{label} 顶层必须是 JSON 对象：{p}")
    return data


def load_contract(path: str | Path) -> dict[str, Any]:
    return load_json(path, "契约")


def load_csv_rows(path: str | Path, label: str) -> tuple[list[dict[str, str]], list[str]]:
    """读取带表头的 CSV；忽略空行与 # 开头的说明行（夹具声明写在注释行）。"""
    p = Path(path)
    if not p.exists():
        raise CheckError(f"{label} 文件不存在：{p}")
    try:
        text = p.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise CheckError(f"{label} 不是 UTF-8 文本：{p}（{exc}）") from exc
    lines = [line for line in text.splitlines() if line.strip() and not line.lstrip().startswith("#")]
    if not lines:
        raise CheckError(f"{label} 为空或只有注释：{p}")
    reader = csv.DictReader(lines)
    fieldnames = list(reader.fieldnames or [])
    if not fieldnames:
        raise CheckError(f"{label} 缺少表头：{p}")
    rows = list(reader)
    return rows, fieldnames


def require_section(contract: dict[str, Any], name: str) -> dict[str, Any]:
    """契约缺少某个检查段或段不是对象时直接报错（退出码 2），不静默通过。"""
    section = contract.get(name)
    if not isinstance(section, dict):
        raise CheckError(f"契约缺少 {name} 段或段不是对象")
    return section


def require_keys(section: dict[str, Any], keys: list[str], name: str) -> None:
    missing = [key for key in keys if key not in section]
    if missing:
        raise CheckError(f"契约 {name} 段缺少字段：{', '.join(missing)}")


def compile_patterns(patterns: Any, label: str) -> list[re.Pattern[str]]:
    if not isinstance(patterns, list) or any(not isinstance(item, str) for item in patterns):
        raise CheckError(f"契约 {label} 必须是正则字符串列表")
    compiled: list[re.Pattern[str]] = []
    for item in patterns:
        try:
            compiled.append(re.compile(item))
        except re.error as exc:
            raise CheckError(f"契约 {label} 正则无效：{item!r}（{exc}）") from exc
    return compiled


def get_path(data: Any, dotted: str) -> tuple[bool, Any]:
    """按点号路径读取嵌套 JSON 字段；返回 (是否存在, 值)。"""
    current: Any = data
    for part in dotted.split("."):
        if not isinstance(current, dict) or part not in current:
            return False, None
        current = current[part]
    return True, current


def is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def check(status: str, check_id: str, detail: str = "", reason: str = "") -> dict[str, Any]:
    item: dict[str, Any] = {"id": check_id, "status": status}
    if detail:
        item["detail"] = detail
    if reason:
        item["reason"] = reason
    return item


def skipped(check_id: str, reason: str) -> dict[str, Any]:
    return check("skip", check_id, reason=reason)


def report(
    command: str,
    input_path: str | Path,
    checks: list[dict[str, Any]],
    required_skip_ids: set[str] | None = None,
) -> dict[str, Any]:
    """汇总检查结果：必需项 skip 视为 fail；可选 skip 不得显示为 ok；skip 不算通过。

    - 任一 fail，或必需项（required_skip_ids）被 skip → status="fail"；
    - 有通过项且含可选 skip → status="ok_with_skip"（不是全通过）；
    - 全部 skip → status="skip"；
    - 其余 → status="ok"。
    """
    failed = [item["id"] for item in checks if item["status"] == "fail"]
    skipped_ids = [item["id"] for item in checks if item["status"] == "skip"]
    passed = [item["id"] for item in checks if item["status"] == "pass"]
    required = set(required_skip_ids or ())
    blocking_skips = [item_id for item_id in skipped_ids if item_id in required]
    if failed or blocking_skips:
        status = "fail"
    elif skipped_ids and passed:
        status = "ok_with_skip"
    elif skipped_ids and not passed:
        status = "skip"
    else:
        status = "ok"
    return {
        "command": command,
        "status": status,
        "input": str(input_path),
        "checks": checks,
        "failed": failed,
        "skipped": skipped_ids,
        "blocking_skips": blocking_skips,
        "note": FIXTURE_NOTICE,
    }


def exit_code_for(result: dict[str, Any]) -> int:
    """只有 status="ok" 才返回 0；ok_with_skip/skip/fail 都返回 1（跳过不算通过）。"""
    return 0 if result.get("status") == "ok" else 1


def scan_patterns(value: Any, patterns: list[re.Pattern[str]], path: str = "") -> list[str]:
    """递归扫描 JSON 中的字符串值；命中正则时返回带路径的说明。"""
    hits: list[str] = []
    if isinstance(value, str):
        for pattern in patterns:
            if pattern.search(value):
                hits.append(f"{path or '<root>'} 命中 {pattern.pattern}")
    elif isinstance(value, dict):
        for key, item in value.items():
            child = f"{path}.{key}" if path else str(key)
            hits.extend(scan_patterns(item, patterns, child))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            hits.extend(scan_patterns(item, patterns, f"{path}[{index}]"))
    return hits


def find_placeholders(value: Any, placeholders: list[str], path: str = "") -> list[str]:
    """递归查找仍是占位值的字符串字段。"""
    hits: list[str] = []
    if isinstance(value, str):
        if value in placeholders:
            hits.append(f"{path or '<root>'}={value!r}")
    elif isinstance(value, dict):
        for key, item in value.items():
            child = f"{path}.{key}" if path else str(key)
            hits.extend(find_placeholders(item, placeholders, child))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            hits.extend(find_placeholders(item, placeholders, f"{path}[{index}]"))
    return hits


def is_placeholder(value: Any, placeholders: list[str]) -> bool:
    return isinstance(value, str) and value in placeholders
