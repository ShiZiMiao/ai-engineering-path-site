"""compliance-risk 公共源共享工具：错误类型、JSON 读取、契约校验、日期/ID 校验与报告格式。

全部输入为用户传入路径或 fixtures/ 下的测试夹具；夹具是测试夹具，不是数据集。
不联网、不调用法务数据库/监管系统/内容审核服务/模型 API、不使用 GPU、不需要 API key。
"""

from __future__ import annotations

import json
from datetime import date, datetime
from pathlib import Path
from typing import Any

FIXTURE_NOTICE = "测试夹具，不是数据集；不用于业务读数/不进入案例圣经"
EXAMPLE_PARAM_NOTICE = "示例参数，不是法律要求、不是合规结论、不是真实组织读数"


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
    except UnicodeDecodeError as exc:
        raise CheckError(f"{label} 不是 UTF-8 文本：{p}（{exc}）") from exc
    if not isinstance(data, dict):
        raise CheckError(f"{label} 顶层必须是 JSON 对象：{p}")
    return data


def load_contract(path: str | Path) -> dict[str, Any]:
    return load_json(path, "契约")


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


def is_text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def is_empty(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, str):
        return not value.strip()
    if isinstance(value, (list, dict)):
        return not value
    return False


def missing_fields(item: Any, fields: list[str]) -> list[str]:
    """返回缺失（不存在或为空）的字段名；空列表视为空。"""
    if not isinstance(item, dict):
        return list(fields)
    return [field for field in fields if field not in item or is_empty(item[field])]


def missing_keys(item: Any, fields: list[str]) -> list[str]:
    """返回不存在或值为 None 的字段名；允许空列表（如未规划缓解）。"""
    if not isinstance(item, dict):
        return list(fields)
    return [field for field in fields if field not in item or item[field] is None]


def parse_date(value: Any) -> date | None:
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        return date.fromisoformat(value.strip())
    except ValueError:
        return None


def parse_utc(ts: Any, label: str) -> datetime:
    """解析以 Z 结尾的 ISO 8601 UTC 时间；失败抛 ValueError，由调用方记为 fail 或退出 2。"""
    if not isinstance(ts, str) or not ts.endswith("Z"):
        raise ValueError(f"{label} 不是以 Z 结尾的 ISO 8601 UTC 时间：{ts!r}")
    try:
        return datetime.fromisoformat(ts[:-1] + "+00:00")
    except ValueError as exc:
        raise ValueError(f"{label} 时间格式无效：{ts!r}（{exc}）") from exc


def check(status: str, check_id: str, detail: str = "", reason: str = "") -> dict[str, Any]:
    item: dict[str, Any] = {"id": check_id, "status": status}
    if detail:
        item["detail"] = detail
    if reason:
        item["reason"] = reason
    return item


def skipped(check_id: str, reason: str) -> dict[str, Any]:
    if not is_text(reason):
        raise CheckError(f"skip 检查 {check_id} 必须带非空 reason")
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


def check_errors(check_id: str, errors: list[str], ok_detail: str) -> dict[str, Any]:
    """把一组错误汇总成一条 pass/fail 检查。"""
    if errors:
        return check("fail", check_id, "; ".join(errors))
    return check("pass", check_id, ok_detail)
