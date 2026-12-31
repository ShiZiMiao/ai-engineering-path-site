"""b10 命令行入口：check / tree / dashboard / attribution / longterm / governance / report。

合成夹具，不是数据集；不用于业务读数、不进入案例圣经。
退出码：0 成功；1 check 发现失败；2 参数/输入错误。
核心决策状态沿用上一章 5 个枚举，不新增、不改名、本章不输出 ship；
长期结果放独立字段 long_term_status（pending/stable/decayed），与 decision_state 并列展示。
所有读数以本机复跑为准，正文不预填数字。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

BASE = Path(__file__).resolve().parent
if str(BASE) not in sys.path:
    sys.path.insert(0, str(BASE))

import attribution  # noqa: E402
import catalog  # noqa: E402
import dashboard  # noqa: E402
import data  # noqa: E402
import governance  # noqa: E402
import longterm  # noqa: E402
import metrics  # noqa: E402
import report  # noqa: E402
from data import GEN_SEED, PREFIXES, REGISTERED_PREFIXES, all_ids, generate  # noqa: E402

DATA_NOTE = "合成夹具，不是数据集；只作本机复跑，不用于业务读数、不进入案例圣经"
REGISTERED_SEEDS = (42, 2029, 2032, 2033, 2034, 2035, 2201, 3031, 3032, 3033, 9101, 9121)


def _write_json(payload: dict[str, Any], path: str | Path) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _emit(payload: dict[str, Any], out: str | None) -> None:
    """始终向终端打印 JSON；指定了 out 时同时写入文件。"""
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    if out:
        _write_json(payload, out)


def cmd_tree(args: argparse.Namespace) -> int:
    fixture = generate()
    payload = {
        "note": DATA_NOTE,
        "seed": GEN_SEED,
        "catalog": catalog.validate_catalog(fixture),
        "tree": catalog.tree_check(fixture),
        "guardrail": catalog.guardrail_binding(fixture),
        "metric_tree": catalog.METRIC_TREE,
    }
    _emit(payload, args.out)
    return 0


def cmd_dashboard(args: argparse.Namespace) -> int:
    fixture = generate()
    payload = {
        "note": DATA_NOTE,
        "seed": GEN_SEED,
        "dashboard": dashboard.summarize(fixture),
    }
    _emit(payload, args.out)
    return 0


def cmd_attribution(args: argparse.Namespace) -> int:
    fixture = generate()
    payload = {
        "note": DATA_NOTE,
        "seed": GEN_SEED,
        "attribution": attribution.prechecks(fixture),
        "product_tree": attribution.decompose_product_change(fixture),
    }
    _emit(payload, args.out)
    return 0


def cmd_longterm(args: argparse.Namespace) -> int:
    fixture = generate()
    payload = {
        "note": DATA_NOTE,
        "seed": GEN_SEED,
        "longterm": longterm.evaluate_longterm(fixture),
    }
    _emit(payload, args.out)
    return 0


def cmd_governance(args: argparse.Namespace) -> int:
    fixture = generate()
    payload = {
        "note": DATA_NOTE,
        "seed": GEN_SEED,
        "governance": governance.check_registry(fixture),
        "registry": governance.registry_summary(fixture),
    }
    _emit(payload, args.out)
    return 0


def cmd_report(args: argparse.Namespace) -> int:
    fixture = generate()
    payload = {
        "note": DATA_NOTE,
        "seed": GEN_SEED,
        "decayed_sample": report.decayed_sample(fixture),
        "reports": report.build_all_reports(fixture),
        "consistency": report.consistency(fixture),
    }
    _emit(payload, args.out)
    return 0


def _check_flags(fixture: Any) -> dict[str, bool]:
    second = generate()
    ids = all_ids(fixture)
    tokens = {data.leading_token(value) for value in ids}
    catalog_result = catalog.validate_catalog(fixture)
    tree = catalog.tree_check(fixture)
    guardrail = catalog.guardrail_binding(fixture)
    board = dashboard.summarize(fixture)
    clean = attribution.decompose_ratio_change(fixture)
    broken = attribution.decompose_ratio_change(
        fixture, baseline_days=list(range(1, 8)), compare_days=list(range(15, 22))
    )
    gap = attribution.decompose_ratio_change(fixture, baseline_days=[17], compare_days=list(range(8, 15)))
    product = attribution.decompose_product_change(fixture)
    lt = longterm.evaluate_longterm(fixture)
    cohorts = {item["cohort_id"]: item for item in lt["cohorts"]}
    cases = lt["observation_vs_experiment"]["cases"]
    gov = governance.check_registry(fixture)
    report_consistency = report.consistency(fixture)
    decayed = report.decayed_sample(fixture)
    definition_keys = {
        "metric_id",
        "key",
        "name",
        "kind",
        "unit",
        "numerator",
        "denominator",
        "window_days",
        "dedup_rule",
        "attribution_window_days",
        "filter_rule",
        "source",
        "version",
        "owner",
        "change_note",
    }
    experiment_keys = {
        "experiment_id",
        "layer",
        "hypothesis",
        "primary_metric",
        "guardrail_metric",
        "start_day",
        "end_day",
        "previous_status",
        "status",
        "traffic_share",
        "decision_state",
        "long_term_status",
        "report_id",
        "experiment_lift",
    }
    checks = {
        "reproducible": (
            [dict(row) for row in fixture.daily] == [dict(row) for row in second.daily]
            and fixture.longterm == second.longterm
            and fixture.experiments == second.experiments
            and fixture.definitions == second.definitions
        ),
        "seed_fixed": GEN_SEED == 10101 and fixture.seed == 10101,
        "seed_not_registered": GEN_SEED not in REGISTERED_SEEDS,
        "id_prefix_ok": data.prefixes_ok(ids),
        "prefixes_exact": tokens == {"XM", "XD", "XH", "XP"},
        "prefixes_disjoint": not (set(PREFIXES) & set(REGISTERED_PREFIXES)),
        "not_other_chapter_fields": not (
            {row.lower() for row in definition_keys}
            & {"listing_id", "converted", "user_id", "item_id", "position", "event_id", "ab_seed"}
        ),
        "definition_keys_fixed": all(set(item) == definition_keys for item in fixture.definitions),
        "experiment_keys_fixed": all(set(item) == experiment_keys for item in fixture.experiments),
        "definitions_valid": catalog_result["ok"],
        "tree_consistent": tree["consistent"] is True
        and catalog.tree_check(fixture, version="v2", days=range(15, 22))["consistent"] is True,
        "guardrail_bound": bool(guardrail["metric_id"]) and guardrail["key"] == catalog.GUARDRAIL_KEY,
        "seen_not_comparable_day": any(
            item["day"] == data.CHANGE_DAY and item["status"] == "not_comparable" for item in board["daily"]
        ),
        "seen_data_gap_day": sorted(item["day"] for item in board["daily"] if item["status"] == "data_gap")
        == sorted(data.QUALITY_FLAGS),
        "seen_denominator_shift": any(item["marker"] == "denominator_shift" for item in board["anomalies"]),
        "small_slice_flagged": any(item["segment"] == "pilot" and item["small_slice"] for item in board["slices"]),
        "wilson_available": metrics.COMMON_INTERVALS_AVAILABLE is True and board["daily"][0]["wilson_low"] is not None,
        "attribution_clean_ok": clean["ok"] is True,
        "attribution_consistent": clean["ok"] is True
        and abs(clean["numerator_contribution"] + clean["denominator_contribution"] - clean["delta"]) < 1e-9
        and abs(clean["reconstructed_delta"] - clean["delta"]) < 1e-9,
        "attribution_cross_version_refused": broken["ok"] is False and bool(broken.get("problems")),
        "attribution_gap_refused": gap["ok"] is False and bool(gap.get("problems")),
        "product_tree_consistent": product["ok"] is True
        and abs(product["reconstructed_delta"] - product["delta"]) <= max(1.0, 0.01 * abs(product["delta"])),
        "longterm_statuses": (
            cohorts["XH0001"]["status"] == "decayed"
            and cohorts["XH0002"]["status"] == "stable"
            and cohorts["XH0003"]["status"] == "pending"
        ),
        "longterm_holdout_present": all(item["holdout_present"] for item in lt["cohorts"]),
        "observation_direction_cases": {item["direction"] for item in cases} >= {"consistent", "inconsistent"},
        "observation_not_comparable_present": any(item["comparability"] == "not_comparable" for item in cases),
        "governance_conflict": len(gov["conflicts"]) >= 1,
        "governance_quota_exceeded": len(gov["quota_exceeded"]) >= 1,
        "governance_invalid_transition": len(gov["invalid_transitions"]) >= 1,
        "governance_missing_report": "XP0006" in gov["missing_reports"],
        "governance_overdue": "XP0007" in gov["overdue_unarchived"],
        "governance_long_term_action": any(
            item["experiment_id"] == "XP0001" and item["action"] == report.DECAY_ACTION
            for item in gov["long_term_actions"]
        ),
        "report_cross_version_flagged": (
            report.build_report(fixture, "XP0001")["caliber_cross_version"] is True
            and report.build_report(fixture, "XP0002")["caliber_cross_version"] is True
            and report.build_report(fixture, "XP0005")["caliber_cross_version"] is False
        ),
        "orthogonal_layers": gov["orthogonal_layers"] is True,
        "decision_states_fixed": list(report.DECISION_STATES)
        == [
            "invalid_srm",
            "guardrail_regression",
            "not_significant",
            "significant_below_threshold",
            "ship_pending_long_term",
        ],
        "no_ship_state": "ship" not in report.DECISION_STATES
        and all(not item["emits_ship"] for item in report.build_all_reports(fixture)),
        "long_term_statuses_fixed": list(report.LONG_TERM_STATUSES)
        == list(longterm.LONG_TERM_STATUSES)
        == ["pending", "stable", "decayed"],
        "decayed_sample_keeps_state": decayed["decision_state"] == "ship_pending_long_term"
        and decayed["long_term_status"] == "decayed"
        and decayed["decision_state_unchanged"] is True
        and decayed["long_term_note"] == report.DECAY_ACTION,
        "report_longterm_consistent": not report_consistency["longterm_mismatches"],
        "no_network_no_sdk": not hasattr(data, "HTTP") and not hasattr(data, "requests"),
        "fixture_declared": "合成夹具" in data.DATA_NOTE,
        "clean_terms": "描述性" in attribution.ATTRIBUTION_NOTE
        and "不是因果" in attribution.ATTRIBUTION_NOTE
        and report.DECAY_ACTION.startswith("长期衰减"),
    }
    return checks


def cmd_check(args: argparse.Namespace) -> int:
    fixture = generate()
    checks = _check_flags(fixture)
    payload = {
        "note": DATA_NOTE,
        "seed": GEN_SEED,
        "prefixes": PREFIXES,
        "registered_prefixes": REGISTERED_PREFIXES,
        "decision_states": list(report.DECISION_STATES),
        "long_term_statuses": list(report.LONG_TERM_STATUSES),
        "status": "pass" if all(checks.values()) else "fail",
        "checks": checks,
    }
    _emit(payload, args.out)
    return 0 if payload["status"] == "pass" else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="b10 业务指标与实验体系合成夹具 CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)
    for name, handler, desc in [
        ("check", cmd_check, "合成夹具与口径自检"),
        ("tree", cmd_tree, "指标目录、指标树与护栏绑定"),
        ("dashboard", cmd_dashboard, "看板汇总、区间与可比性标记"),
        ("attribution", cmd_attribution, "描述性指标拆解（比率与乘法树）"),
        ("longterm", cmd_longterm, "长期观察、衰减、holdout 与观察 vs 实验对照"),
        ("governance", cmd_governance, "实验登记治理检查"),
        ("report", cmd_report, "最小实验报告与长期状态"),
    ]:
        sub = subparsers.add_parser(name, help=desc)
        sub.add_argument("--out", default=None, help="写入路径")
        sub.set_defaults(func=handler)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    args.out = getattr(args, "out", None)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
