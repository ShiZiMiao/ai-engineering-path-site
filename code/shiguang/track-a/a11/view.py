"""A11 只读派生视图：运行时只读 A10 构造用量日志。

派生视图，来源 A10 构造用量日志，不改源；教学运行产物。
不修改或复制源文件、不落盘数据行、不发布、不新增字段/ID/seed/切分/标签。

字段对应关系：A5 结构化日志用 tenant_id，本派生视图沿用 A10 用量日志的 tenant
（同一租户，一行一个 request_id）；a11 构造请求日志夹具另用 rec_id/group_id/ts/
note_text/label/license，由夹具契约映射到角色。
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

BASE = Path(__file__).resolve().parent
A10_USAGE_LOG = BASE.parent / "a10" / "fixtures" / "usage_log.json"
EXPECTED_COLUMNS = [
    "request_id",
    "tenant",
    "task",
    "tier",
    "input_tokens",
    "output_tokens",
    "cache_hit",
    "fallback_used",
    "batch",
    "latency_ms",
]
SOURCE_NOTE = "派生视图，来源 A10 构造用量日志，不改源；教学运行产物"


def _cell(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


def load_view() -> list[dict[str, str]]:
    """只读派生 A10 构造用量日志（R001–R007）；不改源、不落盘。"""
    if not A10_USAGE_LOG.exists():
        raise FileNotFoundError(f"找不到 A10 构造用量日志：{A10_USAGE_LOG}；请确认在仓库内运行。")
    data = json.loads(A10_USAGE_LOG.read_text(encoding="utf-8"))
    entries = data.get("entries")
    if not isinstance(entries, list) or not entries:
        raise ValueError(f"{A10_USAGE_LOG} 没有可用 entries；请勿改用其他来源。")
    rows: list[dict[str, str]] = []
    for entry in entries:
        missing = [c for c in EXPECTED_COLUMNS if c not in entry]
        if missing:
            raise ValueError(f"A10 用量日志字段变化：缺少 {missing}")
        rows.append({c: _cell(entry[c]) for c in EXPECTED_COLUMNS})
    return rows


def to_rows(rows: list[dict[str, str]] | None = None) -> list[dict[str, str]]:
    """返回检查函数可用的字符串行副本；不修改调用方数据。"""
    source = load_view() if rows is None else rows
    return [dict(row) for row in source]


def summary() -> dict[str, Any]:
    """只输出来源、行数与字段名（不写业务读数）。"""
    rows = load_view()
    return {"source": SOURCE_NOTE, "rows": len(rows), "columns": list(EXPECTED_COLUMNS)}


if __name__ == "__main__":
    print(json.dumps(summary(), ensure_ascii=False, indent=2))
