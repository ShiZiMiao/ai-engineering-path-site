"""A18 反馈闭环（离线教学）：固定分类法、状态流、SLA 与闭环统计。

只处理本目录运行时生成的合成测试夹具（`XF…`），不调用真实工单/反馈平台，不联网。
分类法、渠道、严重度与 SLA 都是教学示例枚举/示例参数，不是平台规则、SLO 或增长结论；
反馈闭环机制在本章，上线复盘与作品集叙事素材回链 A19。
"""

from __future__ import annotations

from typing import Any

CHANNELS = ("in_app_rating", "free_text", "ticket", "interview_summary")
TAXONOMY = ("bug", "usability", "pricing", "trust", "other")
SEVERITIES = ("high", "medium", "low")
SEVERITY_SLA_HOURS = {"high": 24, "medium": 72, "low": 168}
ACTION_TYPES = ("add_eval_case", "add_regression_test", "retro_record", "doc_update", "none")

# 教学构造的状态流：new → triaged → in_progress → resolved → closed；wont_fix/duplicate 为终态
STATUS_FLOW: dict[str, tuple[str, ...]] = {
    "new": ("triaged",),
    "triaged": ("in_progress", "duplicate", "wont_fix"),
    "in_progress": ("resolved", "wont_fix"),
    "resolved": ("closed", "in_progress"),
    "closed": (),
    "wont_fix": (),
    "duplicate": (),
}
TERMINAL_STATUSES = ("closed", "wont_fix", "duplicate")
REQUIRED_FIELDS = ("feedback_id", "channel", "category", "severity", "status", "owner", "created_at")

# 教学固定“现在”：与 data.py 的 BASE_TIME=1_800_000_000 对齐，仅用于演示超时未闭环的判定
TEACHING_NOW = 1_800_000_000 + 80 * 3600

EXAMPLE_NOTICE = (
    "测试夹具，不是数据集；分类法、状态流与 SLA 均为示例参数，不是平台规则或 SLO；"
    "闭环率只描述构造夹具算术，不证明增长或因果"
)


def _non_empty_str(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def validate_feedback(record: dict[str, Any]) -> list[str]:
    """按固定顺序返回反馈记录的校验原因码（空列表表示通过）。

    顺序：missing_field → unknown_channel → unknown_category → unknown_severity →
    unknown_status → unknown_action → wont_fix_missing_reason → duplicate_missing_merged_into。
    """
    reasons: list[str] = []
    missing = False
    for field in REQUIRED_FIELDS:
        value = record.get(field)
        if field == "created_at":
            if type(value) is not int:
                missing = True
        elif not _non_empty_str(value):
            missing = True
    if missing:
        reasons.append("missing_field")

    if "channel" in record and record.get("channel") not in CHANNELS:
        reasons.append("unknown_channel")
    if "category" in record and record.get("category") not in TAXONOMY:
        reasons.append("unknown_category")
    if "severity" in record and record.get("severity") not in SEVERITIES:
        reasons.append("unknown_severity")
    status = record.get("status")
    if "status" in record and status not in STATUS_FLOW:
        reasons.append("unknown_status")
    action = record.get("action")
    if action not in (None, "") and action not in ACTION_TYPES:
        reasons.append("unknown_action")
    if status == "wont_fix" and not _non_empty_str(record.get("reason")):
        reasons.append("wont_fix_missing_reason")
    if status == "duplicate" and not _non_empty_str(record.get("merged_into")):
        reasons.append("duplicate_missing_merged_into")
    return reasons


def is_valid_transition(old_status: str, new_status: str) -> bool:
    """状态流转是否合法：新状态必须在旧状态的允许列表中；未知旧状态一律不合法。"""
    return new_status in STATUS_FLOW.get(old_status, ())


def due_at(record: dict[str, Any]) -> int | None:
    """按严重度 SLA 计算处理时限；缺少合法 created_at/severity 时返回 None。"""
    created_at = record.get("created_at")
    severity = record.get("severity")
    if type(created_at) is not int or severity not in SEVERITY_SLA_HOURS:
        return None
    return created_at + SEVERITY_SLA_HOURS[severity] * 3600


def is_overdue(record: dict[str, Any], now: int = TEACHING_NOW) -> bool:
    """处理中（new/triaged/in_progress）且超过处理时限算超时未闭环；终态与 resolved 不算超时。"""
    if record.get("status") not in ("new", "triaged", "in_progress"):
        return False
    limit = due_at(record)
    return limit is not None and limit < now


def merge_duplicates(records: list[dict[str, Any]]) -> dict[str, Any]:
    """收集重复合并留痕：duplicate 记录必须指向存在的另一条反馈；返回 merged 与 issues。"""
    by_id = {r.get("feedback_id"): r for r in records if _non_empty_str(r.get("feedback_id"))}
    merged: list[dict[str, Any]] = []
    issues: list[str] = []
    for record in records:
        if record.get("status") != "duplicate":
            continue
        fid = record.get("feedback_id")
        target = record.get("merged_into")
        if not _non_empty_str(target) or target == fid or target not in by_id:
            issues.append(f"bad_merge_target:{fid}")
            continue
        merged.append({"feedback_id": fid, "into": target, "reason": record.get("reason", "")})
    return {"merged": merged, "issues": issues}


def closure_summary(records: list[dict[str, Any]], now: int = TEACHING_NOW) -> dict[str, Any]:
    """反馈闭环汇总：状态计数、闭环率、未闭环清单、超时未闭环与合并留痕。

    闭环率 = 终态（closed/wont_fix/duplicate）数 / 总数；无记录返回 None。
    未闭环（new/triaged/in_progress/resolved）全部保留在 unclosed_ids 中，不静默消失。
    """
    by_status = {status: 0 for status in STATUS_FLOW}
    by_category = {category: 0 for category in TAXONOMY}
    for record in records:
        status = record.get("status")
        if status in by_status:
            by_status[status] += 1
        category = record.get("category")
        if category in by_category:
            by_category[category] += 1

    total = len(records)
    terminal_count = sum(by_status[status] for status in TERMINAL_STATUSES)
    closure_rate = round(terminal_count / total, 4) if total else None
    unclosed_ids = [record.get("feedback_id") for record in records if record.get("status") not in TERMINAL_STATUSES]

    invalid: list[dict[str, Any]] = []
    valid_ids: set[Any] = set()
    for record in records:
        reasons = validate_feedback(record)
        if reasons:
            invalid.append({"feedback_id": record.get("feedback_id"), "reasons": reasons})
        else:
            valid_ids.add(record.get("feedback_id"))
    overdue_open = sorted(
        record.get("feedback_id")
        for record in records
        if record.get("feedback_id") in valid_ids
        and is_overdue(record, now)
        and _non_empty_str(record.get("feedback_id"))
    )

    merge_info = merge_duplicates(records)
    return {
        "total": total,
        "by_status": by_status,
        "by_category": by_category,
        "terminal_count": terminal_count,
        "closure_rate": closure_rate,
        "unclosed_ids": unclosed_ids,
        "overdue_open": overdue_open,
        "merged": merge_info["merged"],
        "merge_issues": merge_info["issues"],
        "valid": not invalid and not merge_info["issues"],
        "invalid": invalid,
        "now": now,
        "note": "未闭环反馈保留在 unclosed_ids；闭环率只描述构造夹具算术，不证明增长或因果",
        "example_notice": EXAMPLE_NOTICE,
    }
