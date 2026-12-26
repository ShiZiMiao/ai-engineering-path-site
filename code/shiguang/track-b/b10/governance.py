"""b10 实验治理：登记、分层互斥/正交、流量配额、生命周期、缺报告与超期归档。

合成夹具，不是数据集；不用于业务读数、不进入案例圣经。
治理只做规则层：分流哈希、SRM/AA、样本量与统计检验见上一章（B9），本文件不重做、不引入平台 SDK。
"""

from __future__ import annotations

from typing import Any

from data import AS_OF_DAY, OVERDUE_DAYS, Fixture
from longterm import DECAY_ACTION

ACTIVE_STATUSES = {"running", "readout"}
FINAL_STATUSES = {"readout", "archived"}
ALLOWED_TRANSITIONS = {
    "draft": {"running"},
    "running": {"readout"},
    "readout": {"archived"},
    "archived": set(),
}
ALLOWED_STATUSES = {"draft", "running", "readout", "archived"}
QUOTA_LIMIT = 1.0


def _days_overlap(first: dict[str, Any], second: dict[str, Any]) -> bool:
    return int(first["start_day"]) <= int(second["end_day"]) and int(second["start_day"]) <= int(first["end_day"])


def check_registry(fixture: Fixture, as_of_day: int = AS_OF_DAY, quota_limit: float = QUOTA_LIMIT) -> dict[str, Any]:
    """治理检查：互斥冲突、正交层、配额、生命周期、缺报告、超期未归档。"""
    experiments = fixture.experiments
    conflicts: list[dict[str, Any]] = []
    quota_exceeded: list[dict[str, Any]] = []
    invalid_transitions: list[dict[str, Any]] = []
    missing_reports: list[str] = []
    overdue: list[str] = []
    long_term_actions: list[dict[str, Any]] = []
    layers: dict[str, list[dict[str, Any]]] = {}
    for experiment in experiments:
        exp_id = str(experiment["experiment_id"])
        if experiment["decision_state"] == "ship_pending_long_term" and experiment["long_term_status"] == "decayed":
            long_term_actions.append(
                {
                    "experiment_id": exp_id,
                    "decision_state": experiment["decision_state"],
                    "long_term_status": experiment["long_term_status"],
                    "action": DECAY_ACTION,
                }
            )
        layer = str(experiment["layer"])
        status = str(experiment["status"])
        if status not in ALLOWED_STATUSES:
            invalid_transitions.append({"experiment_id": exp_id, "reason": f"unknown_status:{status}"})
        previous = experiment.get("previous_status")
        if previous is not None and status not in ALLOWED_TRANSITIONS.get(str(previous), set()):
            invalid_transitions.append({"experiment_id": exp_id, "reason": f"illegal_transition:{previous}->{status}"})
        if status in FINAL_STATUSES and not experiment.get("report_id"):
            missing_reports.append(exp_id)
        if status in ACTIVE_STATUSES and as_of_day - int(experiment["end_day"]) > OVERDUE_DAYS:
            overdue.append(exp_id)
        layers.setdefault(layer, [])
        if status in ACTIVE_STATUSES:
            layers[layer].append(experiment)

    for layer, members in sorted(layers.items()):
        for index, first in enumerate(members):
            for second in members[index + 1 :]:
                if _days_overlap(first, second):
                    conflicts.append(
                        {
                            "layer": layer,
                            "experiments": [first["experiment_id"], second["experiment_id"]],
                            "overlap_days": [
                                max(int(first["start_day"]), int(second["start_day"])),
                                min(int(first["end_day"]), int(second["end_day"])),
                            ],
                            "reason": "同层互斥实验时间重叠",
                        }
                    )

    for layer, members in sorted(layers.items()):
        share = sum(float(item["traffic_share"]) for item in members)
        if share > quota_limit:
            quota_exceeded.append(
                {
                    "layer": layer,
                    "traffic_share_sum": share,
                    "quota_limit": quota_limit,
                    "experiments": [item["experiment_id"] for item in members],
                }
            )

    return {
        "note": "合成教学登记，不是平台实验记录；治理只做规则层，分流/检验见上一章",
        "experiments": len(experiments),
        "layers": sorted(layers),
        "orthogonal_layers": len(layers) > 1,
        "conflicts": conflicts,
        "quota_exceeded": quota_exceeded,
        "invalid_transitions": invalid_transitions,
        "missing_reports": missing_reports,
        "overdue_unarchived": overdue,
        "long_term_actions": long_term_actions,
        "ok": not (conflicts or quota_exceeded or invalid_transitions or missing_reports or overdue),
    }


def registry_summary(fixture: Fixture) -> list[dict[str, Any]]:
    """实验列表摘要：状态、分层、配额、决策状态与长期状态并列展示（长期衰减时带行动项）。"""
    rows: list[dict[str, Any]] = []
    for experiment in fixture.experiments:
        decay_action = None
        if experiment["decision_state"] == "ship_pending_long_term" and experiment["long_term_status"] == "decayed":
            decay_action = DECAY_ACTION
        rows.append(
            {
                "experiment_id": experiment["experiment_id"],
                "layer": experiment["layer"],
                "status": experiment["status"],
                "traffic_share": experiment["traffic_share"],
                "decision_state": experiment["decision_state"],
                "long_term_status": experiment["long_term_status"],
                "long_term_action": decay_action,
                "report_id": experiment["report_id"],
            }
        )
    return rows


__all__ = [
    "ACTIVE_STATUSES",
    "ALLOWED_STATUSES",
    "ALLOWED_TRANSITIONS",
    "FINAL_STATUSES",
    "QUOTA_LIMIT",
    "check_registry",
    "registry_summary",
]
