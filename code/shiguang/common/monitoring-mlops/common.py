"""monitoring-mlops 公共源共享工具：错误类型、JSON/JSONL/CSV 读取、契约校验与报告格式。

全部输入为用户传入路径或 fixtures/ 下的测试夹具；夹具是测试夹具，不是数据集。
不联网、不调用 APM/日志/追踪/告警/MLOps 平台、不使用 GPU、不需要 API key。
"""

from __future__ import annotations

import csv
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any

FIXTURE_NOTICE = "测试夹具，不是数据集；不用于业务读数/不作为案例数据引用"
EXAMPLE_PARAM_NOTICE = "示例参数，不是 SLO 承诺、不是实测、不是平台事故/读数"
PARAMS_PREFIX_RE = re.compile(r"^#\s*params:\s*(\{.*\})\s*$")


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


def load_jsonl(path: str | Path, label: str) -> list[dict[str, Any]]:
    """读取 JSONL；空行跳过，每行必须是 JSON 对象。行号从 1 开始记入 _line 字段。"""
    p = Path(path)
    if not p.exists():
        raise CheckError(f"{label} 文件不存在：{p}")
    try:
        text = p.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise CheckError(f"{label} 不是 UTF-8 文本：{p}（{exc}）") from exc
    records: list[dict[str, Any]] = []
    for number, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        try:
            item = json.loads(stripped)
        except json.JSONDecodeError as exc:
            raise CheckError(f"{label} 第 {number} 行不是合法 JSON：{exc}") from exc
        if not isinstance(item, dict):
            raise CheckError(f"{label} 第 {number} 行顶层必须是 JSON 对象")
        item = dict(item)
        item["_line"] = number
        records.append(item)
    return records


def load_csv_with_params(path: str | Path, label: str) -> tuple[list[dict[str, str]], list[str], dict[str, Any] | None]:
    """读取带表头的 CSV；忽略空行与 # 说明行。

    夹具可在文件头用 `# params: {...}` 行显式给出窗口/分位/分桶/阈值等参数；
    返回 (rows, fieldnames, params)，没有该行时 params 为 None。
    """
    p = Path(path)
    if not p.exists():
        raise CheckError(f"{label} 文件不存在：{p}")
    try:
        text = p.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise CheckError(f"{label} 不是 UTF-8 文本：{p}（{exc}）") from exc
    params: dict[str, Any] | None = None
    data_lines: list[str] = []
    for raw in text.splitlines():
        stripped = raw.strip()
        if not stripped:
            continue
        if stripped.startswith("#"):
            match = PARAMS_PREFIX_RE.match(stripped)
            if match:
                try:
                    parsed = json.loads(match.group(1))
                except json.JSONDecodeError as exc:
                    raise CheckError(f"{label} 的 # params 不是合法 JSON：{exc}") from exc
                if not isinstance(parsed, dict):
                    raise CheckError(f"{label} 的 # params 顶层必须是 JSON 对象")
                params = parsed
            continue
        data_lines.append(raw)
    if not data_lines:
        raise CheckError(f"{label} 为空或只有注释：{p}")
    reader = csv.DictReader(data_lines)
    fieldnames = list(reader.fieldnames or [])
    if not fieldnames:
        raise CheckError(f"{label} 缺少表头：{p}")
    rows = list(reader)
    return rows, fieldnames, params


def load_params_override(path: str | Path, label: str) -> dict[str, Any]:
    return load_json(path, label)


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


def parse_utc(ts: Any, label: str) -> datetime:
    """解析 ISO 8601 UTC 时间（以 Z 结尾）；失败抛 CheckError，由调用方决定记为 fail 或退出 2。"""
    if not isinstance(ts, str) or not ts.endswith("Z"):
        raise ValueError(f"{label} 不是以 Z 结尾的 ISO 8601 UTC 时间：{ts!r}")
    try:
        return datetime.fromisoformat(ts[:-1] + "+00:00")
    except ValueError as exc:
        raise ValueError(f"{label} 时间格式无效：{ts!r}（{exc}）") from exc


def is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def is_text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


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


def percentile_nearest_rank(values: list[float], pct: float) -> float:
    """nearest-rank 分位数：排序后取第 ceil(pct/100 * n) 个值（1 起）。"""
    if not values:
        raise ValueError("空序列没有分位数")
    ordered = sorted(values)
    rank = max(1, min(len(ordered), int(-(-len(ordered) * pct // 100))))
    return ordered[rank - 1]
