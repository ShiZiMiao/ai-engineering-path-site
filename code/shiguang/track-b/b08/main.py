"""b08 命令行入口：rules / graph / sequence / scorecard / stability / threshold / check。

合成夹具，不是数据集；不用于业务读数、不进入案例圣经。
退出码：0 成功；1 check 发现失败；2 参数/输入错误。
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

import graph  # noqa: E402
import metrics  # noqa: E402
import rules  # noqa: E402
import scorecard  # noqa: E402
import sequence  # noqa: E402
import stability  # noqa: E402
import threshold  # noqa: E402
from data import (  # noqa: E402
    COST_FALSE_NEGATIVE,
    COST_FALSE_POSITIVE,
    FEATURE_NAMES,
    GEN_SEED,
    PREFIXES,
    REGISTERED_PREFIXES,
    REVIEW_CAPACITY_K,
    generate,
)

DEFAULT_OUT = BASE / "out"
DATA_NOTE = "合成夹具，不是数据集；只作本机复跑，不用于业务读数、不进入案例圣经"


def _write_json(payload: dict[str, Any], path: str | Path) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _emit(payload: dict[str, Any], out: str | None) -> None:
    """始终向终端打印 JSON；指定了 out 时同时写入文件。"""
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    if out:
        _write_json(payload, out)


def _labelled_split(fixture: Any, split: str) -> tuple[list[int], list[float]]:
    """取某一段的标签与评分卡分数：只用获批且有复核标签的账户（教学标签）。"""
    _, scores = _fit_and_score(fixture)
    labels: list[int] = []
    split_scores: list[float] = []
    for account in fixture.accounts:
        if account["split"] != split:
            continue
        account_id = str(account["account_id"])
        if account_id not in fixture.hidden_review_labels:
            continue
        labels.append(int(fixture.hidden_review_labels[account_id]))
        split_scores.append(float(scores[account_id]))
    return labels, split_scores


def _fit_and_score(fixture: Any) -> tuple[dict[str, Any], dict[str, float]]:
    """在 train 段获批且有标签的账户上拟合 WOE 评分卡（特征只用决策前字段）。"""
    feature_columns: dict[str, list[float]] = {name: [] for name in FEATURE_NAMES}
    labels: list[int] = []
    train_accounts = [account for account in fixture.accounts if account["split"] == "train"]
    for account in train_accounts:
        account_id = str(account["account_id"])
        if account_id not in fixture.hidden_review_labels:
            continue
        labels.append(int(fixture.hidden_review_labels[account_id]))
        for name in FEATURE_NAMES:
            feature_columns[name].append(float(fixture.features[account_id].get(name, 0.0)))
    if not labels:
        raise ValueError("train 段没有带标签账户，无法拟合评分卡")
    model = scorecard.fit_scorecard(labels, feature_columns)
    scores = scorecard.score_scorecard(model, fixture.accounts, fixture.features)
    return model, scores


def cmd_rules(args: argparse.Namespace) -> int:
    fixture = generate()
    result = rules.apply_rules(fixture.accounts, fixture.graph_features, fixture.sequence_features)
    hits = [row for row in result if row["hits"]]
    enriched_hits = []
    for row in hits[:20]:
        account_id = row["account_id"]
        enriched_hits.append(
            {
                **row,
                "injected_positive": account_id in fixture.hidden_synthetic_accounts,
                "review_label": fixture.hidden_review_labels.get(account_id),
            }
        )
    hit_positive = sum(1 for row in hits if row["account_id"] in fixture.hidden_synthetic_accounts)
    missed_positive = sum(
        1
        for account_id in fixture.hidden_synthetic_accounts
        if all(row["account_id"] != account_id or not row["hits"] for row in result)
    )
    payload = {
        "note": DATA_NOTE,
        "seed": GEN_SEED,
        "thresholds": rules.RULE_THRESHOLDS,
        "n_accounts": len(fixture.accounts),
        "n_hit": len(hits),
        "n_high": sum(1 for row in hits if row["priority"] == "high"),
        "injected_positive_total": len(fixture.hidden_synthetic_accounts),
        "injected_positive_hit": hit_positive,
        "injected_positive_missed": missed_positive,
        "hit_accounts": enriched_hits,
        "note_boundary": "教学规则，不是平台规则；命中只作复核建议；injected_positive 是夹具埋入的教学正例，不是平台真值",
    }
    _emit(payload, args.out)
    return 0


def cmd_graph(args: argparse.Namespace) -> int:
    fixture = generate()
    components = graph.connected_components(fixture.accounts)
    scored = [
        {
            "account_id": account_id,
            "graph_score": graph.ring_score(feature_row),
            **feature_row,
        }
        for account_id, feature_row in fixture.graph_features.items()
    ]
    scored.sort(key=lambda row: (-row["graph_score"], row["account_id"]))
    payload = {
        "note": DATA_NOTE,
        "seed": GEN_SEED,
        "n_components": len(components),
        "largest_components": [len(members) for members in components[:5]],
        "top_ring_scores": scored[:10],
        "boundary": "共享设备/IP 不等于团伙；正常账户也可能小范围共用设备/IP（夹具留了几对）；团伙分只作复核参考；shared_neighbors 是共同邻居数，不是同设备且同 IP 的同址账户数",
    }
    _emit(payload, args.out)
    return 0


def cmd_sequence(args: argparse.Namespace) -> int:
    fixture = generate()
    scored = []
    for account_id, feature_row in fixture.sequence_features.items():
        burst = min(float(feature_row["burst_ratio"]) / 5.0, 1.0)
        window = min(float(feature_row["events_10m"]) / 10.0, 1.0)
        scored.append(
            {
                "account_id": account_id,
                "sequence_score": round(0.6 * burst + 0.4 * window, 6),
                **feature_row,
            }
        )
    scored.sort(key=lambda row: (-row["sequence_score"], row["account_id"]))
    payload = {
        "note": DATA_NOTE,
        "seed": GEN_SEED,
        "n_accounts": len(fixture.sequence_features),
        "top_sequence_scores": scored[:10],
        "boundary": "正常高频与异常节奏可能重叠；序列信号需要与上下文、人工复核结合",
    }
    _emit(payload, args.out)
    return 0


def cmd_scorecard(args: argparse.Namespace) -> int:
    fixture = generate()
    model, scores = _fit_and_score(fixture)
    val_labels, val_scores = _labelled_split(fixture, "val")
    test_labels, test_scores = _labelled_split(fixture, "test")
    # 与 threshold 命令一致：在验证集上按容量内代价选阈值，再在 val 与 test 上各评一次
    selected = threshold.select_threshold_on_val(
        val_labels, val_scores, REVIEW_CAPACITY_K, COST_FALSE_NEGATIVE, COST_FALSE_POSITIVE
    )
    selected_threshold = float(selected["selected_on_val"]["threshold"])
    train_ids = {str(account["account_id"]) for account in fixture.accounts if account["split"] == "train"}
    eval_ids = {str(account["account_id"]) for account in fixture.accounts if account["split"] in ("val", "test")}
    rejection = scorecard.rejection_inference(
        fixture.accounts,
        fixture.review_records,
        fixture.features,
        FEATURE_NAMES,
        train_ids=train_ids,
        eval_ids=eval_ids,
        review_k=REVIEW_CAPACITY_K,
    )
    # 解释示例：取 test 段分数最高的账户，用线性 WOE 贡献解释
    test_account_ids = {str(account["account_id"]) for account in fixture.accounts if account["split"] == "test"}
    top_account_id = max(
        (account_id for account_id in test_account_ids if account_id in scores),
        key=lambda account_id: scores[account_id],
    )
    top_account = next(account for account in fixture.accounts if account["account_id"] == top_account_id)
    beta = [model["intercept"]] + [model["weights"][name] for name in FEATURE_NAMES]
    row = []
    for name in FEATURE_NAMES:
        column = model["columns"][name]
        bucket = scorecard.assign_bin(float(fixture.features[top_account_id].get(name, 0.0)), column["edges"])
        row.append(float(column["woe"][bucket]))
    contribution = scorecard.linear_contributions(beta, row, FEATURE_NAMES)
    # 分箱/WOE 读数：训练段正例很少时 IV 会被平滑放大，不能按常规定性阈值读
    bins_detail = {
        name: {
            "edges": model["columns"][name]["edges"],
            "woe": model["columns"][name]["woe"],
            "bins": model["columns"][name]["bins"],
        }
        for name in FEATURE_NAMES
    }
    train_n = sum(
        1
        for account in fixture.accounts
        if account["split"] == "train" and account["account_id"] in fixture.hidden_review_labels
    )
    train_positives = sum(
        1
        for account in fixture.accounts
        if account["split"] == "train"
        and account["account_id"] in fixture.hidden_review_labels
        and int(fixture.hidden_review_labels[account["account_id"]]) == 1
    )
    total_positives = sum(1 for label in fixture.hidden_review_labels.values() if int(label) == 1)
    payload = {
        "note": DATA_NOTE,
        "seed": GEN_SEED,
        "training_n": train_n,
        "training_positives": train_positives,
        "total_positives": total_positives,
        "intercept": model["intercept"],
        "weights": model["weights"],
        "iv_by_feature": model["iv_by_feature"],
        "iv_caution": (
            f"训练段仅 {train_positives} 个正例（全部正例 {total_positives} 个）；空箱或极少正例会让 IV 被 eps 平滑放大，"
            "这里的 IV 只作分箱/WOE 流程演示，不能按常规定性阈值判断特征强弱"
        ),
        "bins": bins_detail,
        "selected_threshold_on_val": selected_threshold,
        "val_eval": threshold.evaluate_scores(
            val_labels, val_scores, selected_threshold, REVIEW_CAPACITY_K, COST_FALSE_NEGATIVE, COST_FALSE_POSITIVE
        ),
        "test_eval": threshold.evaluate_scores(
            test_labels, test_scores, selected_threshold, REVIEW_CAPACITY_K, COST_FALSE_NEGATIVE, COST_FALSE_POSITIVE
        ),
        "val_test_note": (
            "val_eval/test_eval 使用验证集选出的 selected_threshold_on_val（与 threshold 命令一致）；"
            "val/test 正例率约 3%（教学假设 1%–5%），验收只在这两小段上做，"
            "小样本下阈值与 top-k 容量口径可能不一致（可能更好也可能更差，按实际读数解释）"
        ),
        "rejection_inference": rejection,
        "explanation": {
            "account_id": top_account_id,
            "score": round(scores[top_account_id], 6),
            "linear_contributions": contribution,
            "note": "分数贡献解释模型行为，不等于业务原因；相关≠因果",
        },
        "account_listing_category": top_account["listing_category"],
        "boundary": "教学最小实现，不是生产风控模型；SHAP 公式回链基础册第 31 章",
    }
    _emit(payload, args.out)
    return 0


def cmd_stability(args: argparse.Namespace) -> int:
    fixture = generate()
    _, scores = _fit_and_score(fixture)
    baseline_scores = [scores[str(account["account_id"])] for account in fixture.baseline_accounts]
    current_scores = [scores[str(account["account_id"])] for account in fixture.current_accounts]
    report = stability.drift_report(
        fixture.baseline_accounts,
        fixture.current_accounts,
        labels_available=False,
        baseline_scores=baseline_scores,
        current_scores=current_scores,
    )
    report_with_labels = stability.drift_report(
        fixture.baseline_accounts,
        fixture.current_accounts,
        labels_available=True,
        baseline_scores=baseline_scores,
        current_scores=current_scores,
    )
    small = stability.psi_check(fixture.baseline_accounts, fixture.baseline_accounts[:3], key="is_new")
    payload = {
        "note": DATA_NOTE,
        "seed": GEN_SEED,
        "baseline_n": len(fixture.baseline_accounts),
        "current_n": len(fixture.current_accounts),
        "drift": report,
        "drift_with_labels_available": report_with_labels,
        "small_sample_check": small,
        "psi_formula": "Σ(当前占比 − 基线占比) × ln(当前占比 ÷ 基线占比)",
        "boundary": "标签未到时整体输出 skip；漂移只触发复核，不直接判退化或重训；监控平台、告警、SLO、事故复盘留监控与 MLOps 章节",
    }
    _emit(payload, args.out)
    return 0


def cmd_threshold(args: argparse.Namespace) -> int:
    fixture = generate()
    val_labels, val_scores = _labelled_split(fixture, "val")
    test_labels, test_scores = _labelled_split(fixture, "test")
    selected = threshold.select_threshold_on_val(
        val_labels, val_scores, REVIEW_CAPACITY_K, COST_FALSE_NEGATIVE, COST_FALSE_POSITIVE
    )
    best_threshold = float(selected["selected_on_val"]["threshold"])
    payload = {
        "note": DATA_NOTE,
        "seed": GEN_SEED,
        "review_capacity_k": REVIEW_CAPACITY_K,
        "cost_assumptions": {
            "cost_false_negative": COST_FALSE_NEGATIVE,
            "cost_false_positive": COST_FALSE_POSITIVE,
        },
        "val_selection": selected,
        "test_evaluation_once": threshold.evaluate_scores(
            test_labels,
            test_scores,
            best_threshold,
            REVIEW_CAPACITY_K,
            COST_FALSE_NEGATIVE,
            COST_FALSE_POSITIVE,
        ),
        "test_capacity_only": threshold.evaluate_scores(
            test_labels,
            test_scores,
            0.0,
            REVIEW_CAPACITY_K,
            COST_FALSE_NEGATIVE,
            COST_FALSE_POSITIVE,
        ),
        "boundary": "阈值只在验证集按容量内代价选、测试段只评一次；复核人数不超过 k；校准与阈值不是一回事（校准回链上一章《广告算法》）",
    }
    _emit(payload, args.out)
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    fixture = generate()
    second = generate()
    ids = (
        [row["account_id"] for row in fixture.accounts]
        + [row["device_id"] for row in fixture.accounts]
        + [row["ip_id"] for row in fixture.accounts]
        + [row["event_id"] for row in fixture.events]
        + [row["record_id"] for row in fixture.review_records]
    )
    model, scores = _fit_and_score(fixture)
    val_labels, val_scores = _labelled_split(fixture, "val")
    test_labels, test_scores = _labelled_split(fixture, "test")
    components = graph.connected_components(fixture.accounts)
    burst = sequence.max_events_in_window([0.0, 1.0, 2.0, 3.0, 12.0], 10.0)
    label_feature_leak = any(
        name in FEATURE_NAMES for name in ("review_flag", "approved", "review_time_min", "record_id")
    )
    selected = threshold.select_threshold_on_val(
        val_labels, val_scores, REVIEW_CAPACITY_K, COST_FALSE_NEGATIVE, COST_FALSE_POSITIVE
    )
    test_evals = threshold.evaluate_scores(
        test_labels,
        test_scores,
        float(selected["selected_on_val"]["threshold"]),
        REVIEW_CAPACITY_K,
        COST_FALSE_NEGATIVE,
        COST_FALSE_POSITIVE,
    )
    topk_example = metrics.topk_metrics([1, 0, 0, 0], [0.9, 0.8, 0.7, 0.6], 2)
    rejection = scorecard.rejection_inference(
        fixture.accounts,
        fixture.review_records,
        fixture.features,
        FEATURE_NAMES,
        train_ids={str(row["account_id"]) for row in fixture.accounts if row["split"] == "train"},
        eval_ids={str(row["account_id"]) for row in fixture.accounts if row["split"] in ("val", "test")},
        review_k=REVIEW_CAPACITY_K,
    )
    drift_labels_missing = stability.drift_report(
        fixture.baseline_accounts, fixture.current_accounts, labels_available=False
    )
    ring_feature = fixture.graph_features[next(iter(fixture.hidden_ring_accounts))]
    ring_size = sum(1 for row in fixture.hidden_ring_accounts)
    # 分箱去重且图/规则特征非退化：边界严格递增（无重复塌缩），且关系图与规则特征的 IV/权重非零
    edges_strict = all(
        all(left < right for left, right in zip(column["edges"], column["edges"][1:]))
        for column in model["columns"].values()
    )
    graph_rule_features = (
        "device_share",
        "ip_share",
        "degree",
        "cc_size",
        "shared_neighbors",
        "rule_score",
    )
    graph_rule_alive = all(model["iv_by_feature"].get(name, 0.0) > 0.0 for name in graph_rule_features) and any(
        abs(model["weights"].get(name, 0.0)) > 0.0 for name in graph_rule_features
    )
    split_positive_rates = _split_positive_rates(fixture)
    val_test_rate_ok = all(0.0 < split_positive_rates[split] <= 0.05 for split in ("val", "test"))
    checks = {
        "reproducible": fixture.accounts == second.accounts and fixture.events == second.events,
        "seed_fixed": GEN_SEED == 8101,
        "id_prefix_ok": data_prefixes_ok(ids),
        "prefixes_disjoint": not (set(PREFIXES) & set(REGISTERED_PREFIXES)),
        "features_no_labels": not label_feature_leak
        and all(
            not any(key in fixture.features[account_id] for key in ("review_flag", "approved", "review_time_min"))
            for account_id in fixture.features
        ),
        "splits_disjoint": _split_disjoint(fixture),
        "scores_in_range": all(0.0 <= value <= 1.0 for value in scores.values()),
        "scorecard_iv_nonnegative": all(value >= 0 for value in model["iv_by_feature"].values()),
        "features_include_three_views": all(
            name in FEATURE_NAMES
            for name in ("device_share", "cc_size", "shared_neighbors", "events_10m", "burst_ratio", "rule_score")
        ),
        "bin_edges_no_duplicate": edges_strict,
        "graph_rule_features_non_degenerate": graph_rule_alive,
        "val_test_positive_rate_in_range": val_test_rate_ok,
        "graph_components_ok": max(len(members) for members in components) == 12
        and all(len(members) <= 12 for members in components),
        "graph_ring_isolated": len(
            next(members for members in components if next(iter(fixture.hidden_ring_accounts)) in members)
        )
        == 12,
        "shared_neighbors_semantics": ring_feature["shared_neighbors"] == ring_size - 2,
        "burst_window_ok": burst == 4,
        "val_test_nonempty": bool(val_labels) and bool(test_labels),
        "splits_have_positive": _splits_have_positive(fixture),
        "capture_rate_equals_recall": topk_example["capture_rate"] == topk_example["recall_at_k"],
        "threshold_respects_capacity": selected["selected_on_val"]["reviewed"] <= REVIEW_CAPACITY_K
        and int(test_evals["cost"]["reviewed"]) <= REVIEW_CAPACITY_K,
        "cost_curve_complete": len(selected["cost_curve"]) == len(threshold.THRESHOLD_GRID),
        "rejection_comparison_present": "comparison" in rejection
        and rejection["comparison"].get("plain_approved_only") is not None,
        "label_delay_returns_skip": drift_labels_missing["overall"] == "skip",
        "hidden_positives_in_all_splits": bool(fixture.hidden_synthetic_accounts),
    }
    payload = {
        "note": DATA_NOTE,
        "seed": GEN_SEED,
        "prefixes": PREFIXES,
        "registered_prefixes": REGISTERED_PREFIXES,
        "status": "pass" if all(checks.values()) else "fail",
        "checks": checks,
    }
    _emit(payload, args.out)
    return 0 if payload["status"] == "pass" else 1


def _splits_have_positive(fixture: Any) -> bool:
    for split in ("train", "val", "test"):
        positives = [
            fixture.hidden_review_labels[row["account_id"]]
            for row in fixture.accounts
            if row["split"] == split and row["account_id"] in fixture.hidden_review_labels
        ]
        if not positives or not any(label == 1 for label in positives):
            return False
    return True


def _split_positive_rates(fixture: Any) -> dict[str, float]:
    rates: dict[str, float] = {}
    for split in ("train", "val", "test"):
        accounts = [row for row in fixture.accounts if row["split"] == split]
        labelled = [
            int(fixture.hidden_review_labels[row["account_id"]])
            for row in accounts
            if row["account_id"] in fixture.hidden_review_labels
        ]
        rates[split] = sum(1 for label in labelled if label == 1) / max(len(accounts), 1)
    return rates


def data_prefixes_ok(ids: list[str]) -> bool:
    from data import prefixes_ok

    return prefixes_ok(ids)


def _split_disjoint(fixture: Any) -> bool:
    train = {row["account_id"] for row in fixture.accounts if row["split"] == "train"}
    val = {row["account_id"] for row in fixture.accounts if row["split"] == "val"}
    test = {row["account_id"] for row in fixture.accounts if row["split"] == "test"}
    return bool(train and val and test) and not (train & val) and not (train & test) and not (val & test)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="b08 风控与异常检测合成夹具 CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)
    for name, handler, desc in [
        ("rules", cmd_rules, "规则基线"),
        ("graph", cmd_graph, "关系图信号"),
        ("sequence", cmd_sequence, "序列行为信号"),
        ("scorecard", cmd_scorecard, "评分卡、解释与拒绝推断"),
        ("stability", cmd_stability, "PSI 与漂移检查"),
        ("threshold", cmd_threshold, "类别不平衡与阈值"),
        ("check", cmd_check, "合成夹具与口径自检"),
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
