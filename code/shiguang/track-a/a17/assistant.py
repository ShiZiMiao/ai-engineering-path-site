"""A17 发布助手产品流程（教学桩）：草案状态、人工决策、风险转审与即时反馈。

只做工程流程与离线演练：草案来自 `a17/data.py` 的合成教学集；`title_draft`/`desc_draft`/
`price_suggestion`/`risk_flags` 是教学构造，不是真实 OCR/VLM/LLM 推断，`price_suggestion`
不实现定价公式、不自动覆盖卖家价格；不调用真实模型/服务；不做模型准确率宣称。
本模块只做发布助手版本自身的即时反馈（accept/edit/reject、风险转审、失败），
不实现 A/B 实验、曝光埋点或增长看板（增长侧归 A18）。
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from data import DATA_DIR, DRAFTS_PATH, RISK_FLAG_ENUM

DECISIONS = ("accept", "edit", "reject")

# 教学构造的状态顺序：uploaded → draft_ready → pending_review / ready_to_publish → published / rejected
STATUS_FLOW = {
    "uploaded": ("draft_ready",),
    "draft_ready": ("pending_review", "ready_to_publish"),
    "pending_review": ("ready_to_publish", "rejected"),
    "ready_to_publish": ("published", "rejected"),
    "published": (),
    "rejected": (),
}


def load_drafts(path: Path | None = None) -> list[dict[str, Any]]:
    target = Path(path) if path else DRAFTS_PATH
    if not target.exists():
        raise FileNotFoundError(f"missing drafts file: {target} (run `python main.py data` first)")
    drafts: list[dict[str, Any]] = []
    for line in target.read_text(encoding="utf-8").splitlines():
        if line.strip():
            drafts.append(json.loads(line))
    return drafts


def owner_of(draft: dict[str, Any]) -> str:
    """教学构造的归属规则：一件商品对应一个卖家账号（不是平台真实账号体系）。"""
    return "seller-" + str(draft.get("item_id", "")).lower()


def draft_issues(draft: dict[str, Any]) -> list[str]:
    """校验草案字段：必填、风险枚举、定价建议构造类型；返回固定顺序的问题列表。"""
    issues: list[str] = []
    for key in ("draft_id", "item_id", "image_id", "title_draft", "desc_draft"):
        if not isinstance(draft.get(key), str) or not draft.get(key).strip():
            issues.append(f"missing_{key}")
    flags = draft.get("risk_flags")
    if not isinstance(flags, list):
        issues.append("risk_flags_not_list")
    else:
        for flag in flags:
            if flag not in RISK_FLAG_ENUM:
                issues.append(f"unknown_risk_flag:{flag}")
    price = draft.get("price_suggestion")
    if not isinstance(price, int) or isinstance(price, bool) or price <= 0:
        issues.append("price_suggestion_not_int_yuan")
    if draft.get("human_decision") not in DECISIONS:
        issues.append("human_decision_invalid")
    return issues


def initial_status(draft: dict[str, Any], scan_status: str = "clean") -> str:
    """草案进入流程时的状态：扫描未完成停在 uploaded，否则进入 draft_ready。"""
    if draft_issues(draft):
        return "uploaded"
    if scan_status != "clean":
        return "uploaded"
    return "draft_ready"


def route_bucket(draft: dict[str, Any]) -> str:
    """有风险标记的草案必须转运营复核，无风险标记进入卖家可发布态。"""
    return "pending_review" if draft.get("risk_flags") else "ready_to_publish"


def seller_action(draft: dict[str, Any], decision: str, edited: dict[str, Any] | None = None) -> dict[str, Any]:
    """卖家对草案做 accept/edit/reject；返回新状态、版本历史与反馈事件（不修改原草案）。

    `edit` 会在 `versions` 里追加一条新版本记录（`msg-1`/`msg-2`…，记 `base_version`、
    `version`、`decision` 与改后的标题/描述），`event["version"]` 指向新版本号；
    `accept`/`reject` 沿用当前版本号，不产生新版本。
    """
    if decision not in DECISIONS:
        return {"status": "error", "error": f"unknown decision: {decision}", "event": None}
    updated = dict(draft)
    versions = [dict(v) for v in draft.get("draft_versions", [])]
    current_version = versions[-1]["version"] if versions else "seller-v1"
    if edited:
        for key in ("title_draft", "desc_draft", "attr_category", "attr_color", "attr_condition"):
            if key in edited:
                updated[key] = edited[key]
    if decision == "edit":
        current_version = f"msg-{len(versions) + 1}"
        versions.append(
            {
                "version": current_version,
                "base_version": versions[-1]["version"] if versions else "seller-v1",
                "decision": "edit",
                "title_draft": updated.get("title_draft"),
                "desc_draft": updated.get("desc_draft"),
            }
        )
        updated["draft_versions"] = versions
    else:
        updated["draft_versions"] = versions
    if decision == "reject":
        status = "rejected"
    elif draft.get("risk_flags"):
        status = "pending_review"
    else:
        status = "ready_to_publish"
    event = {
        "draft_id": draft.get("draft_id"),
        "decision": decision,
        "risk_flags": list(draft.get("risk_flags", [])),
        "version": current_version,
        "edited": bool(edited),
    }
    return {"status": status, "draft": updated, "event": event, "versions": versions}


def travel_status(current: str, target: str) -> bool:
    """检查状态转移是否在允许的流程内。"""
    return target in STATUS_FLOW.get(current, ())


def feedback_metrics(
    events: list[dict[str, Any]], failures: int = 0, latency_ms: list[int] | None = None
) -> dict[str, Any]:
    """发布助手版本自身的即时反馈口径；空输入时比率为 None，不是 0。"""
    counts = {name: 0 for name in DECISIONS}
    escalated = 0
    for event in events:
        decision = event.get("decision")
        if decision in counts:
            counts[decision] += 1
        if event.get("risk_flags"):
            escalated += 1
    total = sum(counts.values())
    lat = sorted(latency_ms or [])
    p95 = lat[min(len(lat) - 1, max(0, -(-95 * len(lat) // 100) - 1))] if lat else None

    def ratio(num: int, den: int) -> float | None:
        return round(num / den, 4) if den else None

    return {
        "total_decisions": total,
        "accept": counts["accept"],
        "edit": counts["edit"],
        "reject": counts["reject"],
        "accept_rate": ratio(counts["accept"], total),
        "edit_rate": ratio(counts["edit"], total),
        "reject_rate": ratio(counts["reject"], total),
        "risk_escalation_count": escalated,
        "risk_escalation_rate": ratio(escalated, total),
        "failure_count": failures,
        "failure_rate": ratio(failures, total + failures),
        "p95_ms": p95,
        "note": "发布助手版本自身的即时反馈（教学构造事件），不是增长指标，不能证明因果或增长效果",
    }


def run_assistant(drafts_path: Path | None = None) -> dict[str, Any]:
    """离线跑一遍草案状态机：初始状态、流转目标与即时反馈汇总。"""
    drafts = load_drafts(drafts_path)
    states: dict[str, int] = {name: 0 for name in STATUS_FLOW}
    events: list[dict[str, Any]] = []
    issues: list[str] = []
    for draft in drafts:
        for issue in draft_issues(draft):
            issues.append(f"{draft.get('draft_id')}:{issue}")
        status = initial_status(draft)
        if status == "draft_ready":
            status = route_bucket(draft)
        states[status] = states.get(status, 0) + 1
        gold = draft.get("human_decision")
        if gold in DECISIONS:
            result = seller_action(draft, gold)
            if result["event"]:
                events.append(result["event"])
    summary = {
        "draft_count": len(drafts),
        "states": states,
        "issues": issues,
        "feedback": feedback_metrics(events),
        "example_notice": "教学构造草案集与教学桩输出，不是平台真实发布数据、不是模型评测",
    }
    return summary


def write_summary(summary: dict[str, Any], out_dir: Path | None = None) -> Path:
    target_dir = Path(out_dir) if out_dir else DATA_DIR
    target_dir.mkdir(parents=True, exist_ok=True)
    path = target_dir / "run_summary.json"
    path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path
