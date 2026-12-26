"""alerts：SLO 错误预算与告警规则判定（ok / pending / firing / resolved / skip），含静默与去重。

阈值、SLO、窗口、持续条件、恢复条件全部来自规则夹具与观测夹具，契约不内置默认阈值。
缺少规则必需字段或 SLO 字段 → CheckError（退出码 2）；观测窗口不足 → skip 写原因。
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from common import (
    CheckError,
    check,
    is_number,
    is_text,
    load_json,
    parse_utc,
    report,
    require_keys,
    require_section,
    skipped,
)

REQUIRED_CONTRACT_KEYS = [
    "required_rule_fields",
    "required_slo_fields",
    "required_observation_fields",
    "allowed_severities",
    "allowed_comparators",
]
REQUIRED_RECOVERY_KEYS = ["comparator", "threshold", "for_s"]
COMPARATORS = {
    ">": lambda a, b: a > b,
    ">=": lambda a, b: a >= b,
    "<": lambda a, b: a < b,
    "<=": lambda a, b: a <= b,
}


def _validate_contract(contract: dict[str, Any]) -> dict[str, Any]:
    section = require_section(contract, "alerts")
    require_keys(section, REQUIRED_CONTRACT_KEYS, "alerts")
    for key in ("required_rule_fields", "required_slo_fields", "required_observation_fields"):
        if not isinstance(section[key], list) or not section[key]:
            raise CheckError(f"契约 alerts.{key} 必须是非空列表")
    for key in ("allowed_severities", "allowed_comparators"):
        if not isinstance(section[key], list) or not section[key]:
            raise CheckError(f"契约 alerts.{key} 必须是非空列表")
    unknown = set(section["allowed_comparators"]) - set(COMPARATORS)
    if unknown:
        raise CheckError(f"契约 alerts.allowed_comparators 含不支持的值：{sorted(unknown)}")
    return section


def _validate_rules(
    rules_doc: dict[str, Any],
    slos_doc: dict[str, Any],
    contract_section: dict[str, Any],
) -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]]]:
    raw_rules = rules_doc.get("rules")
    raw_slos = slos_doc.get("slos")
    if not isinstance(raw_rules, list):
        raise CheckError("告警规则夹具缺少 rules 列表")
    if not isinstance(raw_slos, list):
        raise CheckError("SLO 夹具缺少 slos 列表")
    slos: dict[str, dict[str, Any]] = {}
    for index, slo in enumerate(raw_slos):
        if not isinstance(slo, dict):
            raise CheckError(f"第 {index + 1} 个 SLO 不是对象")
        missing = [key for key in contract_section["required_slo_fields"] if key not in slo]
        if missing:
            raise CheckError(f"SLO 第 {index + 1} 个缺少字段：{', '.join(missing)}")
        if not is_number(slo["target"]) or not 0 < slo["target"] < 1:
            raise CheckError(f"SLO {slo['slo_id']} 的 target 必须在 (0,1) 内")
        if not is_number(slo["window_s"]) or slo["window_s"] <= 0:
            raise CheckError(f"SLO {slo['slo_id']} 的 window_s 必须为正数")
        slos[str(slo["slo_id"])] = slo
    rules: list[dict[str, Any]] = []
    for index, rule in enumerate(raw_rules):
        if not isinstance(rule, dict):
            raise CheckError(f"第 {index + 1} 条告警规则不是对象")
        missing = [key for key in contract_section["required_rule_fields"] if key not in rule]
        if missing:
            raise CheckError(f"告警规则第 {index + 1} 条缺少字段：{', '.join(missing)}")
        for key in ("threshold", "window_s", "for_s"):
            if not is_number(rule[key]) or rule[key] < 0:
                raise CheckError(f"规则 {rule.get('rule_id')} 的 {key} 必须是非负数字")
        if rule["window_s"] <= 0:
            raise CheckError(f"规则 {rule['rule_id']} 的 window_s 必须为正数")
        if rule["comparator"] not in COMPARATORS:
            raise CheckError(f"规则 {rule['rule_id']} 的比较符不支持：{rule['comparator']!r}")
        if rule["severity"] not in contract_section["allowed_severities"]:
            raise CheckError(f"规则 {rule['rule_id']} 的严重级不在允许值内：{rule['severity']!r}")
        if not is_text(rule["runbook_ref"]):
            raise CheckError(f"规则 {rule['rule_id']} 缺 runbook_ref")
        if rule["slo_id"] not in slos:
            raise CheckError(f"规则 {rule['rule_id']} 引用了不存在的 slo_id：{rule['slo_id']!r}")
        recovery = rule["recovery_condition"]
        if not isinstance(recovery, dict):
            raise CheckError(f"规则 {rule['rule_id']} 的 recovery_condition 必须是对象")
        missing_recovery = [key for key in REQUIRED_RECOVERY_KEYS if key not in recovery]
        if missing_recovery:
            raise CheckError(f"规则 {rule['rule_id']} 的恢复条件缺字段：{', '.join(missing_recovery)}")
        if recovery["comparator"] not in COMPARATORS:
            raise CheckError(f"规则 {rule['rule_id']} 的恢复比较符不支持：{recovery['comparator']!r}")
        if not is_number(recovery["threshold"]) or not is_number(recovery["for_s"]) or recovery["for_s"] < 0:
            raise CheckError(f"规则 {rule['rule_id']} 的恢复阈值/持续时长无效")
        rules.append(rule)
    return rules, slos


def _evaluate_rule(
    rule: dict[str, Any],
    observations: list[dict[str, Any]],
) -> dict[str, Any]:
    rule_id = rule["rule_id"]
    if not observations:
        return {
            "rule_id": rule_id,
            "slo_id": rule["slo_id"],
            "state": "skip",
            "reason": "该规则没有任何观测样本，不能判定为健康",
        }
    points = sorted(observations, key=lambda item: item["ts_dt"])
    span = (points[-1]["ts_dt"] - points[0]["ts_dt"]).total_seconds()
    if span < rule["window_s"]:
        return {
            "rule_id": rule_id,
            "slo_id": rule["slo_id"],
            "state": "skip",
            "reason": f"观测跨度 {span:g}s 小于聚合窗口 window_s={rule['window_s']:g}s，窗口不足",
        }
    if span < rule["for_s"]:
        return {
            "rule_id": rule_id,
            "slo_id": rule["slo_id"],
            "state": "skip",
            "reason": f"观测跨度 {span:g}s 小于持续时间条件 for_s={rule['for_s']:g}s，窗口不足",
        }
    comparator = COMPARATORS[rule["comparator"]]
    recovery = rule["recovery_condition"]
    recovery_cmp = COMPARATORS[recovery["comparator"]]
    state = "ok"
    breach_since: datetime | None = None
    recover_since: datetime | None = None
    transitions: list[dict[str, Any]] = []
    last: dict[str, Any] | None = None
    for point in points:
        value = point["value"]
        breaching = comparator(value, rule["threshold"])
        recovering = recovery_cmp(value, recovery["threshold"])
        previous = state
        if state in ("ok", "pending"):
            if breaching:
                if breach_since is None:
                    breach_since = point["ts_dt"]
                if (point["ts_dt"] - breach_since).total_seconds() >= rule["for_s"]:
                    state = "firing"
                else:
                    state = "pending"
            else:
                breach_since = None
                state = "ok"
        elif state == "firing":
            if recovering:
                if recover_since is None:
                    recover_since = point["ts_dt"]
                if (point["ts_dt"] - recover_since).total_seconds() >= recovery["for_s"]:
                    state = "resolved"
                    breach_since = None
            else:
                recover_since = None
                if not breaching:
                    state = "pending"
                    breach_since = point["ts_dt"]
        elif state == "resolved":
            if breaching:
                breach_since = point["ts_dt"]
                recover_since = None
                state = "pending"
        if previous != state:
            transitions.append({"ts": point["ts"], "from": previous, "to": state, "value": value})
        last = {
            "ts": point["ts"],
            "value": value,
            "breaching": breaching,
            "recovering": recovering,
        }
    silenced = bool(rule.get("silenced", False))
    return {
        "rule_id": rule_id,
        "slo_id": rule["slo_id"],
        "state": state,
        "indicator": rule["indicator"],
        "comparator": rule["comparator"],
        "threshold": rule["threshold"],
        "window_s": rule["window_s"],
        "for_s": rule["for_s"],
        "severity": rule["severity"],
        "runbook_ref": rule["runbook_ref"],
        "dedup_key": rule.get("dedup_key"),
        "silenced": silenced,
        "notification": "suppressed_by_silence"
        if silenced
        else ("notify" if state in ("firing", "resolved") else "none"),
        "last_point": last,
        "transitions": transitions,
    }


def _evaluate_slo(slo: dict[str, Any], observations: list[dict[str, Any]]) -> dict[str, Any]:
    slo_id = slo["slo_id"]
    if not observations:
        return {
            "slo_id": slo_id,
            "sli": slo["sli"],
            "target": slo["target"],
            "window_s": slo["window_s"],
            "status": "skip",
            "reason": "该 SLO 没有观测样本，不能算错误预算",
        }
    total = sum(float(item["total"]) for item in observations)
    bad = sum(float(item["bad"]) for item in observations)
    if total <= 0:
        return {
            "slo_id": slo_id,
            "sli": slo["sli"],
            "target": slo["target"],
            "window_s": slo["window_s"],
            "status": "skip",
            "reason": "总事件数为 0，错误预算无定义",
        }
    allowed_bad_rate = round(1.0 - slo["target"], 6)
    bad_rate = round(bad / total, 6)
    consumed = round(bad_rate / allowed_bad_rate, 6)
    remaining = round(1.0 - consumed, 6)
    return {
        "slo_id": slo_id,
        "sli": slo["sli"],
        "target": slo["target"],
        "window_s": slo["window_s"],
        "status": "ok",
        "total": total,
        "bad": bad,
        "bad_rate": bad_rate,
        "allowed_bad_rate": allowed_bad_rate,
        "error_budget_consumed": consumed,
        "error_budget_remaining": remaining,
        "budget_exhausted": remaining < 0,
    }


def _check_dedup(rules: list[dict[str, Any]], outcomes: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    active: dict[str, list[str]] = {}
    for rule in rules:
        key = rule.get("dedup_key")
        if not key:
            continue
        outcome = outcomes[rule["rule_id"]]
        if outcome["state"] in ("firing", "pending"):
            active.setdefault(str(key), []).append(rule["rule_id"])
    duplicates = []
    for key, rule_ids in sorted(active.items()):
        if len(rule_ids) > 1:
            duplicates.append(
                {
                    "dedup_key": key,
                    "rule_ids": rule_ids,
                    "suppressed_rule_ids": rule_ids[1:],
                    "reason": "同一 dedup_key 多条规则同时触发，仅保留首条通知，其余去重",
                }
            )
    return duplicates


def run_alerts(
    rules_path: str,
    observations_path: str,
    contract: dict[str, Any],
) -> dict[str, Any]:
    section = _validate_contract(contract)
    rules_doc = load_json(rules_path, "告警规则")
    observations_doc = load_json(observations_path, "告警观测")
    slos_doc = rules_doc
    if "slos" not in slos_doc:
        if "slos" not in observations_doc:
            raise CheckError("告警规则或观测夹具必须包含 slos 列表")
        slos_doc = observations_doc
    rules, slos = _validate_rules(rules_doc, slos_doc, section)

    raw_observations = observations_doc.get("observations")
    if not isinstance(raw_observations, list):
        raise CheckError("告警观测夹具缺少 observations 列表")
    grouped: dict[str, list[dict[str, Any]]] = {}
    for index, item in enumerate(raw_observations, start=1):
        if not isinstance(item, dict):
            raise CheckError(f"第 {index} 条观测不是对象")
        missing = [key for key in section["required_observation_fields"] if key not in item]
        if missing:
            raise CheckError(f"第 {index} 条观测缺少字段：{', '.join(missing)}")
        try:
            ts_dt = parse_utc(item["ts"], f"第 {index} 条观测 ts")
        except ValueError as exc:
            raise CheckError(str(exc)) from exc
        if not is_number(item["value"]):
            raise CheckError(f"第 {index} 条观测 value 不是数字")
        entry = dict(item)
        entry["ts_dt"] = ts_dt
        grouped.setdefault(str(item["rule_id"]), []).append(entry)

    checks: list[dict[str, Any]] = [check("pass", "rules_loaded", f"{len(rules)} 条规则、{len(slos)} 个 SLO")]
    rule_outcomes: dict[str, dict[str, Any]] = {}
    for rule in rules:
        outcome = _evaluate_rule(rule, grouped.get(rule["rule_id"], []))
        rule_outcomes[rule["rule_id"]] = outcome
        if outcome["state"] == "skip":
            checks.append(skipped(f"rule:{rule['rule_id']}", outcome["reason"]))
        elif outcome["state"] == "firing":
            checks.append(check("fail", f"rule:{rule['rule_id']}", "firing：持续越线，应通知并按 runbook 处置"))
        else:
            checks.append(check("pass", f"rule:{rule['rule_id']}", f"state={outcome['state']}"))

    slo_outcomes: list[dict[str, Any]] = []
    raw_slo_obs = observations_doc.get("slo_observations", [])
    if not isinstance(raw_slo_obs, list):
        raise CheckError("告警观测夹具的 slo_observations 必须是列表")
    slo_grouped: dict[str, list[dict[str, Any]]] = {}
    for index, item in enumerate(raw_slo_obs, start=1):
        if not isinstance(item, dict) or any(key not in item for key in ("slo_id", "total", "bad")):
            raise CheckError(f"第 {index} 条 SLO 观测缺 slo_id/total/bad")
        if not is_number(item["total"]) or not is_number(item["bad"]) or item["total"] < 0 or item["bad"] < 0:
            raise CheckError(f"第 {index} 条 SLO 观测的 total/bad 必须是非负数字")
        slo_grouped.setdefault(str(item["slo_id"]), []).append(item)
    for slo_id in sorted(slos):
        outcome = _evaluate_slo(slos[slo_id], slo_grouped.get(slo_id, []))
        slo_outcomes.append(outcome)
        if outcome["status"] == "skip":
            checks.append(skipped(f"slo:{slo_id}", outcome["reason"]))
        elif outcome["budget_exhausted"]:
            checks.append(check("fail", f"slo:{slo_id}", "错误预算已耗尽"))
        else:
            checks.append(check("pass", f"slo:{slo_id}", f"remaining={outcome['error_budget_remaining']}"))

    dedup = _check_dedup(rules, rule_outcomes)
    # 去重后未保留首条的活跃规则，通知统一标 suppressed_by_dedup（不再显示 notify）。
    for group in dedup:
        for suppressed_rule_id in group.get("suppressed_rule_ids", []):
            outcome = rule_outcomes.get(suppressed_rule_id)
            if outcome is not None and outcome.get("notification") == "notify":
                outcome["notification"] = "suppressed_by_dedup"
    result = report("alerts", rules_path, checks)
    result.update(
        {
            "observations": str(observations_path),
            "rules": [rule_outcomes[rule["rule_id"]] for rule in rules],
            "slos": slo_outcomes,
            "deduplicated": dedup,
            "example_notice": "示例参数，不是 SLO 承诺、不是实测、不是平台事故/读数",
        }
    )
    return result
