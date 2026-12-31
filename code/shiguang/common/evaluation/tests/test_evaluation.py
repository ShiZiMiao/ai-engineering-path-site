"""pytest 用例：软件测试 + 数据测试（夹具为手写构造行，不是数据集）。

覆盖：分类/回归/排序/偏好指标与缺角色边界、raw agreement/kappa 与退化、Wilson 与配对 bootstrap
可复现（同 seed 同结果）、校准分箱与空箱 skip、回归门禁 pass/fail/skip 与退出码、stub judge 偏差、
CLI 子命令退出码。
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

BASE = Path(__file__).resolve().parents[1]
FIXTURES = BASE / "fixtures"
sys.path.insert(0, str(BASE))

from agreement import cohen_kappa, dual_label_agreement, raw_agreement  # noqa: E402
from calibration import calibration_report  # noqa: E402
from gate import gate_exit_code, load_metrics_report, regression_gate  # noqa: E402
from intervals import bootstrap_mean_diff, paired_interval, wilson_interval  # noqa: E402
from judge_stub import judge_agreement, judge_pair, stub_score  # noqa: E402
from metrics import (  # noqa: E402
    MetricError,
    classification_metrics,
    load_contract,
    preference_metrics,
    ranking_metrics,
    read_csv_rows,
    regression_metrics,
)


def _contract(**overrides):
    contract = load_contract(FIXTURES / "contract.json")
    contract.update(overrides)
    return contract


def _rows(name: str):
    rows, _ = read_csv_rows(FIXTURES / name)
    return rows


def test_classification_metrics_on_fixture():
    report = classification_metrics(_rows("fixture_classification.csv"), _contract())
    assert report["task"] == "classification"
    assert report["n"] == 16
    # 阈值 0.5：正例 8 个；score>=0.5 的 9 个（6 个真正例 + 3 个假正例）
    assert report["confusion"] == {"tp": 6, "fp": 3, "tn": 5, "fn": 2}
    assert report["metrics"]["precision"] == pytest.approx(6 / 9)
    assert report["metrics"]["recall"] == pytest.approx(6 / 8)
    assert report["metrics"]["roc_auc"] is not None
    assert 0.5 < report["metrics"]["roc_auc"] <= 1.0
    subgroups = report["subgroups"]["groups"]
    assert subgroups["G1"]["status"] == "ok"
    # G2 只有 4 行，小于 min_support=5 → skip 并写原因，不静默计算切片
    assert subgroups["G2"]["status"] == "skip"
    assert "min_support" in subgroups["G2"]["reason"]


def test_classification_missing_role_raises():
    contract = _contract(score_col=None)
    with pytest.raises(MetricError):
        classification_metrics(_rows("fixture_classification.csv"), contract)


def test_classification_division_by_zero_is_null_not_zero():
    # 全部判负：precision 分母为 0 → null + 原因
    rows = [
        {"fx_id": "A", "label": "1", "score": "0.10", "group_code": "G1", "event_time": "t"},
        {"fx_id": "B", "label": "0", "score": "0.20", "group_code": "G1", "event_time": "t"},
    ]
    report = classification_metrics(rows, _contract())
    assert report["metrics"]["precision"] is None
    assert "precision" in report["unavailable"]
    assert report["metrics"]["roc_auc"] is not None


def test_classification_single_class_auc_null():
    rows = [
        {"fx_id": "A", "label": "1", "score": "0.9", "group_code": "G1", "event_time": "t"},
        {"fx_id": "B", "label": "1", "score": "0.8", "group_code": "G1", "event_time": "t"},
    ]
    report = classification_metrics(rows, _contract())
    assert report["metrics"]["roc_auc"] is None
    assert "roc_auc" in report["unavailable"]


def test_regression_metrics_and_mape_zero_boundary():
    report = regression_metrics(_rows("fixture_regression.csv"), _contract())
    assert report["task"] == "regression"
    assert report["metrics"]["mae"] == pytest.approx(13.0)
    assert report["metrics"]["mape"] is not None
    rows = [
        {"fx_id": "A", "label": "0", "score": "10"},
        {"fx_id": "B", "label": "100", "score": "110"},
    ]
    zero_report = regression_metrics(rows, _contract())
    assert zero_report["metrics"]["mape"] is None
    assert "0" in zero_report["unavailable"]["mape"]


def test_ranking_metrics_hand_calculation():
    report = ranking_metrics(_rows("fixture_ranking.csv"), _contract())
    assert report["task"] == "ranking"
    assert report["k"] == 3
    assert report["queries"] == 3
    # QX01 top3 = [2,0,3]：相关总数 3，命中 2 → Recall@3=2/3；MRR=1（第 1 位相关）
    q1 = report["per_query"]["QX01"]
    assert q1["recall_at_k"] == pytest.approx(2 / 3)
    assert q1["mrr"] == pytest.approx(1.0)
    # QX02 top3 = [0,1,0]：相关总数 3，命中 1 → Recall@3=1/3；MRR=1/2
    q2 = report["per_query"]["QX02"]
    assert q2["recall_at_k"] == pytest.approx(1 / 3)
    assert q2["mrr"] == pytest.approx(0.5)
    assert report["metrics"]["ndcg_at_k"] is not None
    assert 0.0 <= report["metrics"]["ndcg_at_k"] <= 1.0


def test_ranking_requires_k_threshold():
    contract = _contract()
    contract["thresholds"].pop("k")
    with pytest.raises(MetricError):
        ranking_metrics(_rows("fixture_ranking.csv"), contract)


def test_mrr_is_not_truncated_by_k():
    rows = [
        {"query_code": "QX99", "rank_pos": "1", "label": "0"},
        {"query_code": "QX99", "rank_pos": "2", "label": "0"},
        {"query_code": "QX99", "rank_pos": "3", "label": "0"},
        {"query_code": "QX99", "rank_pos": "4", "label": "1"},
    ]
    contract = _contract()
    contract["thresholds"]["k"] = 3
    report = ranking_metrics(rows, contract)
    q = report["per_query"]["QX99"]
    assert q["recall_at_k"] == pytest.approx(0.0)
    assert q["mrr"] == pytest.approx(0.25)
    assert q["ndcg_at_k"] == pytest.approx(0.0)


def test_preference_metrics_tie_handling():
    report = preference_metrics(_rows("fixture_predictions_v1_v2.csv"), _contract())
    assert report["task"] == "preference"
    assert report["n"] == 20
    total = sum(report["counts"].values())
    assert total == 20
    assert report["metrics"]["tie_rate"] == pytest.approx(report["counts"]["tie"] / 20)
    non_tie = report["counts"]["v1"] + report["counts"]["v2"]
    assert report["metrics"]["v1_win_rate_non_tie"] == pytest.approx(report["counts"]["v1"] / non_tie)


def test_agreement_fixture_matches_kappa_formula():
    rows = _rows("fixture_dual_labels.csv")
    report = dual_label_agreement(rows, _contract())
    assert report["n"] == 20
    assert report["status"] == "ok"
    a = [(row["rater_jia"] or "").strip() for row in rows]
    b = [(row["rater_yi"] or "").strip() for row in rows]
    observed = sum(1 for x, y in zip(a, b) if x == y) / len(a)
    assert report["raw_agreement"] == pytest.approx(observed)
    categories = set(a) | set(b)
    pe = sum((a.count(c) / len(a)) * (b.count(c) / len(b)) for c in categories)
    assert report["p_e"] == pytest.approx(pe)
    assert report["kappa"] == pytest.approx((observed - pe) / (1 - pe))
    assert report["disagreements"] == sum(1 for x, y in zip(a, b) if x != y)


def test_kappa_degenerate_and_empty_label():
    same = ["v2"] * 10
    report = cohen_kappa(same, same)
    assert report["kappa"] is None
    assert report["raw_agreement"] == 1.0
    assert "skip" in report["note"]
    with pytest.raises(MetricError):
        cohen_kappa(["v1", ""], ["v1", "v2"])
    with pytest.raises(MetricError):
        raw_agreement(["v1"], ["v1", "v2"])


def test_kappa_high_agreement_low_kappa_trap():
    # 20 条里 18 条都是 v2，只有 2 条不一致：raw 高、kappa 明显更低
    a = ["v2"] * 18 + ["v1", "tie"]
    b = ["v2"] * 16 + ["v1", "v1", "v1", "tie"]
    report = cohen_kappa(a, b)
    assert report["raw_agreement"] >= 0.8
    assert report["kappa"] < report["raw_agreement"]


def test_wilson_interval_bounds_and_symmetry():
    low, high = wilson_interval(7, 10, 1.96)
    assert 0 <= low < 7 / 10 < high <= 1
    low2, high2 = wilson_interval(700, 1000, 1.96)
    assert (high2 - low2) < (high - low)
    with pytest.raises(MetricError):
        wilson_interval(3, 0, 1.96)
    with pytest.raises(MetricError):
        wilson_interval(11, 10, 1.96)


def test_bootstrap_reproducible_with_same_seed():
    diffs = [1.0, 0.0, -1.0, 1.0, 0.0, 0.0, 1.0, -1.0, 0.0, 1.0]
    first = bootstrap_mean_diff(diffs, seed=7, iters=500, confidence=0.95)
    second = bootstrap_mean_diff(diffs, seed=7, iters=500, confidence=0.95)
    assert first == second


def test_paired_interval_requires_seed_and_outputs_fields():
    contract = _contract()
    contract["thresholds"].pop("bootstrap_seed")
    with pytest.raises(MetricError):
        paired_interval(_rows("fixture_predictions_v1_v2.csv"), contract)
    report = paired_interval(_rows("fixture_predictions_v1_v2.csv"), _contract())
    assert report["n"] == 20
    assert report["paired"]["bootstrap_seed"] == 20261223
    assert report["paired"]["point"] == pytest.approx(0.1)
    assert report["paired"]["ci_low"] <= report["paired"]["ci_high"]
    a = report["systems"]["sys_v1"]
    assert a["rate"] == pytest.approx(a["successes"] / 20)


def test_calibration_report_bins_and_empty_bin_skip():
    report = calibration_report(_rows("fixture_classification.csv"), _contract())
    assert report["n"] == 16
    assert len(report["bins"]) == 5
    assert report["ece"] >= 0.0
    assert 0.0 <= report["brier"] <= 1.0
    # fixture 的分数覆盖 0–1 的多个箱；空箱标记 skip 并写原因
    assert all(item["status"] in {"ok", "skip"} for item in report["bins"])
    rows = [
        {"fx_id": "A", "label": "1", "score": "0.95", "group_code": "G1", "event_time": "t"},
        {"fx_id": "B", "label": "0", "score": "0.90", "group_code": "G1", "event_time": "t"},
    ]
    sparse = calibration_report(rows, _contract())
    assert len(sparse["empty_bins"]) == 4
    assert any(item["status"] == "skip" for item in sparse["bins"])
    with pytest.raises(MetricError):
        calibration_report([{"fx_id": "A", "label": "1", "score": "1.5"}], _contract())


def test_regression_gate_pass_degraded_and_missing_tolerance():
    contract = _contract()
    baseline = load_metrics_report(FIXTURES / "fixture_baseline.json", "baseline")
    candidate = load_metrics_report(FIXTURES / "fixture_candidate.json", "candidate")
    degraded = load_metrics_report(FIXTURES / "fixture_candidate_degraded.json", "candidate")
    ok_report = regression_gate(baseline, candidate, contract)
    assert ok_report["status"] == "pass"
    assert gate_exit_code(ok_report["status"]) == 0
    bad_report = regression_gate(baseline, degraded, contract)
    assert bad_report["status"] == "fail"
    assert gate_exit_code(bad_report["status"]) == 1
    assert [item["metric"] for item in bad_report["degraded"]] == ["f1"]
    contract_no_tol = _contract()
    contract_no_tol["gate_tolerances"].pop("f1")
    skip_report = regression_gate(baseline, candidate, contract_no_tol)
    assert skip_report["status"] == "skip"
    assert gate_exit_code(skip_report["status"]) == 0
    assert any(item["metric"] == "f1" for item in skip_report["skipped"])
    missing = regression_gate(baseline, {"accuracy": 0.8}, contract)
    assert missing["status"] == "fail"
    with pytest.raises(MetricError):
        load_metrics_report(FIXTURES / "contract.json", "baseline")
    bad_contract = _contract()
    bad_contract.pop("gate_tolerances")
    with pytest.raises(MetricError):
        regression_gate(baseline, candidate, bad_contract)


def test_regression_gate_lower_is_better_direction():
    contract = _contract()
    contract["gate_tolerances"] = {"mae": 0.5}
    contract["higher_is_better"] = {"mae": False}
    ok = regression_gate({"mae": 10.0}, {"mae": 10.4}, contract)
    assert ok["status"] == "pass"
    bad = regression_gate({"mae": 10.0}, {"mae": 10.6}, contract)
    assert bad["status"] == "fail"


def test_stub_judge_is_deterministic_and_bias_modes():
    good = "- 轻便易携\n- 适合通勤\n- 日常收纳"
    weak = "TODO"
    assert stub_score(good) == stub_score(good)
    assert stub_score(good) > stub_score(weak)
    assert judge_pair(good, weak, order="ab") == "v1"
    assert judge_pair(weak, good, order="ab") == "v2"
    assert judge_pair(weak, good, order="ab", position_bias=True) == "v1"
    assert judge_pair(weak, good, order="ba", position_bias=True) == "v2"
    longer = "- 轻便易携 --- 适合通勤与日常收纳"
    shorter = "- 通勤"
    assert judge_pair(shorter, longer, length_bias=True) == "v2"
    assert judge_pair(longer, shorter, order="ba", length_bias=True) == "v1"
    agreement = judge_agreement(_rows("fixture_predictions_v1_v2.csv"), _contract())
    assert agreement["n"] == 20
    assert "stub" in agreement["note"]
    assert 0.0 <= agreement["order_flip_rate"] <= 1.0


def _run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    return subprocess.run(
        [sys.executable, str(BASE / "main.py"), *args],
        cwd=str(BASE),
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
    )


def test_cli_exit_codes_and_default_fixtures():
    ok = _run_cli("agreement")
    assert ok.returncode == 0, ok.stderr
    payload = json.loads(ok.stdout)
    assert payload["n"] == 20
    gate_pass = _run_cli("gate")
    assert gate_pass.returncode == 0
    gate_fail = _run_cli("gate", "--candidate", str(FIXTURES / "fixture_candidate_degraded.json"))
    assert gate_fail.returncode == 1
    broken = _run_cli("metrics", "--task", "classification", "--input", str(FIXTURES / "does_not_exist.csv"))
    assert broken.returncode == 2
    assert "输入文件不存在" in broken.stderr


def test_cli_metrics_all_tasks():
    for task in ("classification", "regression", "ranking", "preference"):
        proc = _run_cli("metrics", "--task", task)
        assert proc.returncode == 0, f"{task}: {proc.stderr}"
        payload = json.loads(proc.stdout)
        assert payload["task"] == task
        assert payload["status"] == "ok"
