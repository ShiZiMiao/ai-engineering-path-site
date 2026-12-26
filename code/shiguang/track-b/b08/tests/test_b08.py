"""b08 软件测试：合成风控夹具、规则/图/序列、评分卡与 WOE/IV、拒绝推断、PSI、阈值与边界。

夹具是运行时生成的合成夹具，不是数据集；不用于业务读数、不进入案例圣经。
测试只用小规模验证链路、确定性与规则边界，不对风控效果下结论。
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
if str(BASE) not in sys.path:
    sys.path.insert(0, str(BASE))

import data  # noqa: E402
import graph  # noqa: E402
import main as b08_main  # noqa: E402
import metrics  # noqa: E402
import rules  # noqa: E402
import scorecard  # noqa: E402
import sequence  # noqa: E402
import stability  # noqa: E402
import threshold  # noqa: E402


def test_data_reproducible_and_prefixed():
    first = data.generate()
    second = data.generate()
    assert first.accounts == second.accounts
    assert first.events == second.events
    assert first.review_records == second.review_records
    assert data.GEN_SEED == 8101
    assert first.seed == 8101


def test_prefixes_disjoint_and_leading_token():
    fixture = data.generate()
    ids = (
        [row["account_id"] for row in fixture.accounts]
        + [row["device_id"] for row in fixture.accounts]
        + [row["ip_id"] for row in fixture.accounts]
        + [row["event_id"] for row in fixture.events]
        + [row["record_id"] for row in fixture.review_records]
    )
    tokens = {data.leading_token(value) for value in ids}
    assert tokens == {"RU", "RD", "RI", "RE", "RC"}
    assert data.prefixes_ok(ids)
    # 按开头连续字母判定：RU 与 R 是不同的前缀
    assert data.leading_token("RU0001") == "RU"
    assert data.leading_token("R0001") == "R"
    assert not (tokens & set(data.REGISTERED_PREFIXES))
    # 防御性检查：旧的短前缀不再出现
    assert not any(value.startswith("R0") or value.startswith("D0") or value.startswith("I0") for value in ids)


def test_splits_disjoint_and_features_no_labels():
    fixture = data.generate()
    train = {row["account_id"] for row in fixture.accounts if row["split"] == "train"}
    val = {row["account_id"] for row in fixture.accounts if row["split"] == "val"}
    test = {row["account_id"] for row in fixture.accounts if row["split"] == "test"}
    assert train and val and test
    assert not (train & val) and not (train & test) and not (val & test)
    assert set(data.FEATURE_NAMES).isdisjoint({"review_flag", "approved", "review_time_min", "record_id"})


def test_scores_in_range_and_splits_have_labels():
    fixture = data.generate()
    for split in ("train", "val", "test"):
        labels = [
            fixture.hidden_review_labels[row["account_id"]]
            for row in fixture.accounts
            if row["split"] == split and row["account_id"] in fixture.hidden_review_labels
        ]
        assert labels and any(label == 1 for label in labels)


def test_rules_apply_and_hit_accounts():
    fixture = data.generate()
    result = rules.apply_rules(fixture.accounts, fixture.graph_features, fixture.sequence_features)
    assert len(result) == len(fixture.accounts)
    hits = [row for row in result if row["hits"]]
    assert hits
    assert all(0.0 <= row["rule_score"] <= 1.0 for row in result)
    for row in hits:
        assert set(row["hits"]).issubset(
            {"burst", "shared_device", "shared_ip", "new_account_burst", "repetitive_actions"}
        )


def test_graph_components_and_ring_score():
    fixture = data.generate()
    components = graph.connected_components(fixture.accounts)
    assert components
    # 团伙 12 个账户单独成一分量，不和正常账户连成巨分量
    ring_member = next(iter(fixture.hidden_ring_accounts))
    ring_component = next(members for members in components if ring_member in members)
    assert len(ring_component) == 12
    assert set(ring_component) == fixture.hidden_ring_accounts
    assert max(len(members) for members in components) == 12
    features = graph.graph_features(fixture.accounts)
    assert set(features) == {row["account_id"] for row in fixture.accounts}
    # 团伙 12 人共用设备/IP：每人的邻居是另外 11 人，这 11 人彼此也相连 → 共同邻居 = 10（= 12 − 2）
    ring_row = features[ring_member]
    assert ring_row["cc_size"] == 12
    assert ring_row["shared_neighbors"] == 10
    assert 0.0 <= graph.ring_score(ring_row) <= 1.0
    # 单独一个账户没有共享设备/IP：degree=0、shared_neighbors=0
    solo = next(
        account_id for account_id, row in features.items() if row["device_share"] == 1.0 and row["ip_share"] == 1.0
    )
    assert features[solo]["degree"] == 0
    assert features[solo]["shared_neighbors"] == 0


def test_sequence_window_burst_and_features():
    assert sequence.max_events_in_window([0.0, 1.0, 2.0, 3.0, 12.0], 10.0) == 4
    # 时间戳差不超过 window 的两个端点都算在窗内
    assert sequence.max_events_in_window([0.0, 10.0, 20.0], 10.0) == 2
    assert sequence.max_events_in_window([], 10.0) == 0
    fixture = data.generate()
    features = sequence.sequence_features(fixture.events)
    ring_member = next(iter(fixture.hidden_ring_accounts))
    # 团伙账户 60 条事件都落在 [0,30] 分钟内、动作单一
    assert features[ring_member]["events_10m"] >= 8
    assert features[ring_member]["action_switch_ratio"] == 0.0
    for row in features.values():
        assert row["burst_ratio"] >= 0.0
        assert 0.0 <= row["action_switch_ratio"] <= 1.0


def test_woe_iv_formula_and_scorecard():
    labels = [1, 0, 1, 0, 0, 0]
    values = [9.0, 8.0, 1.0, 2.0, 3.0, 4.0]
    table = scorecard.woe_iv(labels, values, [5.0])
    top_bin = table["bins"][1]
    # 上箱：坏 1、好 1；坏占比 1/2、好占比 1/4 → WOE = ln(2)
    assert abs(top_bin["woe"] - math.log(2.0)) < 1e-4
    assert table["iv"] > 0
    columns = {"x": values, "y": [1.0, 2.0, 3.0, 4.0, 5.0, 6.0]}
    model = scorecard.fit_scorecard(labels, columns, n_bins=2)
    assert set(model["weights"]) == {"x", "y"}
    assert all(value >= 0 for value in model["iv_by_feature"].values())
    scores = scorecard.score_scorecard(model, [], {})
    assert scores == {}


def test_bin_edges_discrete_unique_values_and_no_collapse():
    # 二值/离散计数特征：唯一取值 <= n_bins 时按取值中点建箱，不塌缩
    assert scorecard.bin_edges([1.0, 1.0, 2.0, 12.0]) == [1.5, 7.0]
    assert scorecard.bin_edges([1.0, 1.0, 1.0]) == []
    assert scorecard.bin_edges([0.0, 0.0, 0.35, 1.0, 1.0]) == [0.175, 0.675]
    # 连续特征的分位边界严格递增（去重）
    edges = scorecard.bin_edges([float(index) for index in range(1, 21)])
    assert all(left < right for left, right in zip(edges, edges[1:]))
    assert len(edges) == 3
    # 离散特征的 1 与 12 落在不同箱
    discrete_edges = scorecard.bin_edges([1.0, 1.0, 1.0, 12.0, 12.0, 12.0])
    assert scorecard.assign_bin(1.0, discrete_edges) != scorecard.assign_bin(12.0, discrete_edges)


def test_fixture_graph_rule_features_non_degenerate():
    fixture = data.generate()
    train_accounts = [row["account_id"] for row in fixture.accounts if row["split"] == "train"]
    labelled = [account_id for account_id in train_accounts if account_id in fixture.hidden_review_labels]
    labels = [int(fixture.hidden_review_labels[account_id]) for account_id in labelled]
    columns = {
        name: [float(fixture.features[account_id].get(name, 0.0)) for account_id in labelled]
        for name in data.FEATURE_NAMES
    }
    model = scorecard.fit_scorecard(labels, columns)
    # 边界严格递增，无重复塌缩
    for column in model["columns"].values():
        assert all(left < right for left, right in zip(column["edges"], column["edges"][1:]))
    # 关系图与规则特征在训练集产生非零 IV 与非零权重
    alive_features = ("device_share", "ip_share", "degree", "cc_size", "shared_neighbors", "rule_score")
    for name in alive_features:
        assert model["iv_by_feature"][name] > 0.0, name
    assert any(abs(model["weights"][name]) > 0.0 for name in alive_features)


def test_rejection_inference_strata_and_weights():
    fixture = data.generate()
    result = scorecard.rejection_inference(fixture.accounts, fixture.review_records)
    assert result["approved_count"] > 0
    assert result["rejected_count"] > 0
    assert set(result["reweight_by_stratum"]) == {"new", "old"}
    assert all(weight >= 1.0 for weight in result["reweight_by_stratum"].values())
    # 新账户获批率更低 → 重加权系数更大
    assert result["reweight_by_stratum"]["new"] >= result["reweight_by_stratum"]["old"]
    assert "comparison" in result
    # 带特征时给出两套模型对照（仅获批样本训练 vs 分层重加权，加权贯穿 WOE/IV 与逻辑回归）
    train_ids = {row["account_id"] for row in fixture.accounts if row["split"] == "train"}
    eval_ids = {row["account_id"] for row in fixture.accounts if row["split"] in ("val", "test")}
    compared = scorecard.rejection_inference(
        fixture.accounts,
        fixture.review_records,
        fixture.features,
        data.FEATURE_NAMES,
        train_ids=train_ids,
        eval_ids=eval_ids,
        review_k=data.REVIEW_CAPACITY_K,
    )
    comparison = compared["comparison"]
    assert comparison["train_n"] > 0
    assert comparison["eval_n"] > 0
    assert set(comparison["plain_approved_only"]["weights"]) == set(data.FEATURE_NAMES)
    assert set(comparison["reweighted_by_stratum"]["weights"]) == set(data.FEATURE_NAMES)
    assert "delta_average_precision" in comparison
    assert comparison["plain_approved_only"]["topk"]["k"] <= data.REVIEW_CAPACITY_K


def test_linear_and_exact_shapley_additivity():
    beta = [0.1, 0.5, -0.2]
    contributions = scorecard.linear_contributions(beta, [2.0, 3.0], ["a", "b"])
    assert abs(contributions["total_logit"] - (0.1 + 0.5 * 2.0 - 0.2 * 3.0)) < 1e-9

    def predict(features):
        return 0.3 * features[0] - 0.4 * features[1] + 0.2 * features[2]

    result = scorecard.exact_shapley(predict, [1.0, 2.0, 3.0], ["a", "b", "c"])
    assert result["additivity_ok"] is True
    assert abs(result["sum_contributions"] - result["expected_difference"]) < 1e-4


def test_psi_identical_zero_and_drift_and_small_sample():
    same = metrics.psi([50, 50], [50, 50])
    assert abs(same["psi"]) < 1e-9
    drift = metrics.psi([80, 20], [50, 50])
    assert drift["psi"] > 0
    fixture = data.generate()
    report = stability.drift_report(
        fixture.baseline_accounts,
        fixture.current_accounts,
        labels_available=True,
    )
    # 标签可用时：is_new 当前段新账户更多 → review_required；同时含分数分布/数值特征检查
    assert report["overall"] == "review_required"
    features_checked = {check["feature"] for check in report["features"]}
    assert {"is_new", "account_age_days", "events_10m"} <= features_checked
    is_new_check = next(check for check in report["features"] if check["feature"] == "is_new")
    assert is_new_check["status"] == "review_required"
    # 标签未到：整体输出 skip（仍报告 PSI 供参考，但不据此判退化）
    delayed = stability.drift_report(fixture.baseline_accounts, fixture.current_accounts, labels_available=False)
    assert delayed["overall"] == "skip"
    assert "标签未到" in delayed["overall_reason"]
    small = stability.psi_check(fixture.baseline_accounts, fixture.baseline_accounts[:3], key="is_new")
    assert small["status"] == "skip" and "样本不足" in small["reason"]
    # 分数分布检查：同一分数分布 PSI≈0；明显偏移时 > 0
    same_scores = stability.score_drift_check([0.3] * 25, [0.3] * 25)
    assert same_scores["status"] == "ok" and abs(same_scores["psi"]) < 1e-9
    shifted = stability.score_drift_check([0.1] * 25, [0.9] * 25)
    assert shifted["status"] == "review_required"


def test_threshold_selection_and_topk():
    labels = [1, 0, 1, 0, 0, 0, 0, 0]
    scores = [0.9, 0.8, 0.3, 0.2, 0.1, 0.05, 0.02, 0.01]
    # capture_rate 与 recall_at_k 同口径 = 查到的正例 / 全部正例（1/2）；不是 precision
    topk = metrics.topk_metrics(labels, scores, 2)
    assert topk["recall_at_k"] == 0.5
    assert topk["capture_rate"] == 0.5
    assert topk["precision_at_k"] == 0.5
    # 例：labels=[1,0,0,0], k=2 → precision=0.5, recall=capture=1.0（捕获率不是 precision）
    example = metrics.topk_metrics([1, 0, 0, 0], [0.9, 0.8, 0.7, 0.6], 2)
    assert example["precision_at_k"] == 0.5
    assert example["recall_at_k"] == 1.0
    assert example["capture_rate"] == 1.0
    selected = threshold.select_threshold_on_val(labels, scores, 2, 5.0, 1.0)
    # 复核容量是硬约束：任何阈值点复核人数都不超过 k，且代价曲线完整
    assert len(selected["cost_curve"]) == len(threshold.THRESHOLD_GRID)
    assert all(point["reviewed"] <= 2 for point in selected["cost_curve"])
    assert selected["selected_on_val"]["reviewed"] <= 2
    evaluated = threshold.evaluate_scores(labels, scores, 0.5, 2, 5.0, 1.0)
    assert evaluated["reviewed"] <= 2
    assert evaluated["cost"]["reviewed"] <= 2
    assert evaluated["accuracy"] is not None
    assert evaluated["average_precision"] is not None
    # precision_above_threshold 用超阈值候选计数做分母，precision_in_capacity 用容量内清单；两者可以不同
    above = threshold.evaluate_scores([1, 0, 0, 0], [0.9, 0.8, 0.7, 0.6], 0.0, 2, 5.0, 1.0)
    assert above["above_threshold"] == 4
    assert above["precision_above_threshold"] == 0.25
    assert above["precision_in_capacity"] == 0.5
    assert above["recall_above_threshold"] == 1.0
    assert above["recall_in_capacity"] == 1.0
    # 容量内代价：k=2 时只会给前 2 条算误报，其余正例记漏报
    capacity_cost = metrics.cost_at_threshold(labels, scores, 0.0, 5.0, 1.0, review_capacity=2)
    assert capacity_cost["reviewed"] == 2
    assert capacity_cost["missed"] == 1
    assert capacity_cost["false_alarm"] == 1


def test_classification_summary_uses_common_metrics():
    summary = metrics.classification_summary([1, 0, 1, 0], [0.9, 0.2, 0.4, 0.1], 0.5)
    assert summary["n"] == 4
    assert summary["metrics"]["average_precision"] > 0
    assert summary["metrics"]["roc_auc"] == 1.0


def test_cli_check_passes(capsys):
    code = b08_main.main(["check"])
    assert code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["status"] == "pass"
    assert payload["seed"] == 8101
    assert payload["prefixes"] == ["RU", "RD", "RI", "RE", "RC"]
    assert "不是数据集" in payload["note"]


def test_cli_all_subcommands_run(capsys):
    for command in ("rules", "graph", "sequence", "scorecard", "stability", "threshold"):
        code = b08_main.main([command])
        assert code == 0
        payload = json.loads(capsys.readouterr().out)
        assert "note" in payload and "不是数据集" in payload["note"]
