"""b08 规则基线：可解释的教学风控规则与命中原因。

合成夹具，不是数据集；不用于业务读数、不进入案例圣经。
规则只是教学假设，不是平台规则；命中结果只作复核建议，不在本章做处置决定。
"""

from __future__ import annotations

from typing import Any

RULE_THRESHOLDS = {
    "burst_events_10m": 8,
    "device_share": 4,
    "ip_share": 6,
}


def apply_rules(
    accounts: list[dict[str, Any]],
    graph_features: dict[str, dict[str, float]],
    sequence_features: dict[str, dict[str, float]],
) -> list[dict[str, Any]]:
    """逐账户套用规则，输出命中原因、分数与优先级；无命中时 hits 为空。"""
    results: list[dict[str, Any]] = []
    for account in accounts:
        account_id = str(account["account_id"])
        graph = graph_features.get(account_id, {})
        sequence = sequence_features.get(account_id, {})
        hits: list[str] = []
        score = 0.0
        if float(sequence.get("events_10m", 0.0)) >= RULE_THRESHOLDS["burst_events_10m"]:
            hits.append("burst")
            score += 0.35
        if float(graph.get("device_share", 1.0)) >= RULE_THRESHOLDS["device_share"]:
            hits.append("shared_device")
            score += 0.3
        if float(graph.get("ip_share", 1.0)) >= RULE_THRESHOLDS["ip_share"]:
            hits.append("shared_ip")
            score += 0.25
        if int(account.get("is_new", 0)) == 1 and float(sequence.get("events_10m", 0.0)) >= 4:
            hits.append("new_account_burst")
            score += 0.2
        if float(sequence.get("action_switch_ratio", 0.0)) < 0.1 and float(sequence.get("events_10m", 0.0)) >= 5:
            hits.append("repetitive_actions")
            score += 0.15
        results.append(
            {
                "account_id": account_id,
                "hits": hits,
                "rule_score": round(min(score, 1.0), 6),
                "priority": "high" if score >= 0.5 else ("medium" if score >= 0.25 else "low"),
            }
        )
    return sorted(results, key=lambda row: (-row["rule_score"], row["account_id"]))
