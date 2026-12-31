"""b07 软件测试：合成广告夹具、pCTR/pCVR 基线、校准、eCPM/竞价、预算控制与边界。

夹具是运行时生成的合成夹具，不是数据集；不用于业务读数、不进入案例圣经。
测试只用小规模验证链路、确定性与规则边界，不对广告效果下结论。
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
if str(BASE) not in sys.path:
    sys.path.insert(0, str(BASE))

import auction  # noqa: E402
import budget  # noqa: E402
import calibrate  # noqa: E402
import data  # noqa: E402
import main as b07_main  # noqa: E402
import metrics  # noqa: E402
import pctr  # noqa: E402


def test_data_reproducible_and_prefixed():
    first = data.generate()
    second = data.generate()
    assert first.advertisers == second.advertisers
    assert first.ads == second.ads
    assert first.train_log == second.train_log
    assert first.calib_log == second.calib_log
    assert first.test_log == second.test_log
    assert all(row["ad_id"].startswith("AD") for row in first.ads)
    assert all(row["adv_id"].startswith("ADV") for row in first.advertisers)
    assert all(row["exposure_id"].startswith("EXP") for row in first.logs)
    assert all(row["user_id"].startswith("AUID") for row in first.logs)


# 已登记教学集的 ID 字母 token（前缀口径 = 开头连续字母，如 EXP / AUID / IM / U）
REGISTERED_TOKENS = {
    "B",
    "BI",
    "BM",
    "BU",
    "C",
    "DA",
    "DF",
    "E",
    "EV",
    "F",
    "FAM",
    "G",
    "IM",
    "INQ",
    "IP",
    "IT",
    "K",
    "KB",
    "L",
    "LE",
    "M",
    "MD",
    "ME",
    "MQ",
    "O",
    "OC",
    "P",
    "PA",
    "PF",
    "PR",
    "PV",
    "Q",
    "R",
    "RQ",
    "S",
    "SM",
    "SP",
    "T",
    "U",
    "WO",
    "X",
}


def _leading_token(value: str) -> str:
    token = ""
    for char in value:
        if char.isalpha():
            token += char
        else:
            break
    return token


def test_splits_disjoint_and_no_registered_prefixes():
    fixture = data.generate()
    train_ids = {row["exposure_id"] for row in fixture.train_log}
    calib_ids = {row["exposure_id"] for row in fixture.calib_log}
    test_ids = {row["exposure_id"] for row in fixture.test_log}
    assert train_ids and calib_ids and test_ids
    assert not (train_ids & calib_ids)
    assert not (train_ids & test_ids)
    assert not (calib_ids & test_ids)
    ids = (
        [row["ad_id"] for row in fixture.ads]
        + [row["adv_id"] for row in fixture.advertisers]
        + [row["exposure_id"] for row in fixture.logs]
        + [row["request_id"] for row in fixture.logs]
        + [row["user_id"] for row in fixture.logs]
    )
    tokens = {_leading_token(value) for value in ids}
    assert tokens == {"AD", "ADV", "EXP", "ARQ", "AUID"}
    # 已登记前缀按字母 token 精确比对（EXP != E、AUID != U、ADV != AD）
    assert not (tokens & REGISTERED_TOKENS)
    # 防御性检查：旧的 IMP/USR 前缀不再出现
    assert not any(value.startswith("IMP") or value.startswith("USR") for value in ids)


def test_logs_are_consistent():
    fixture = data.generate()
    for row in fixture.logs:
        assert row["clicked"] in (0, 1) and row["converted"] in (0, 1)
        if row["converted"] == 1:
            assert row["clicked"] == 1
        assert row["slot"] in data.SLOTS
        assert 0 <= row["segment"] < data.N_SEGMENTS
    assert all(row["split"] == "train" for row in fixture.train_log)
    assert all(row["split"] == "calib" for row in fixture.calib_log)
    assert all(row["split"] == "test" for row in fixture.test_log)


def test_pctr_features_exclude_labels():
    assert "clicked" not in pctr.FEATURE_NAMES
    assert "converted" not in pctr.FEATURE_NAMES
    assert "exposure_id" not in pctr.FEATURE_NAMES
    assert set(pctr.FEATURE_NAMES) == {"ad_id", "match"}


def test_pctr_and_pcvr_in_range_and_deterministic():
    fixture = data.generate()
    ctr_table = pctr.fit_ctr(fixture.train_log)
    clicked = [row for row in fixture.train_log if row["clicked"] == 1]
    cvr_table = pctr.fit_cvr(clicked)
    first = pctr.score_rows(fixture.test_log, ctr_table, cvr_table)
    second = pctr.score_rows(fixture.test_log, ctr_table, cvr_table)
    assert first == second
    assert all(0.0 <= row["pctr_raw"] <= 1.0 for row in first)
    assert all(0.0 <= row["pcvr_raw"] <= 1.0 for row in first)


def test_pctr_raw_overpredicts_before_calibration():
    """历史流量集中在高点击广告位，检验原始分在近期段是否明显偏高（夹具设计的预期现象）。"""
    fixture = data.generate()
    ctr_table = pctr.fit_ctr(fixture.train_log)
    cvr_table = pctr.fit_cvr([row for row in fixture.train_log if row["clicked"] == 1])
    calib_scored = pctr.score_rows(fixture.calib_log, ctr_table, cvr_table)
    summary = pctr.evaluate_pctr(calib_scored)
    assert summary["mean_pred"] > summary["actual_rate"]


def test_calibrators_reduce_ece_on_test():
    fixture = data.generate()
    ctr_table = pctr.fit_ctr(fixture.train_log)
    cvr_table = pctr.fit_cvr([row for row in fixture.train_log if row["clicked"] == 1])
    calib = pctr.score_rows(fixture.calib_log, ctr_table, cvr_table)
    test = pctr.score_rows(fixture.test_log, ctr_table, cvr_table)
    report = calibrate.compare_calibrators(
        [int(row["clicked"]) for row in calib],
        [float(row["pctr_raw"]) for row in calib],
        [int(row["clicked"]) for row in test],
        [float(row["pctr_raw"]) for row in test],
        n_bins=10,
    )
    raw_ece = report["raw"]["test"]["ece"]
    assert report["platt"]["test"]["ece"] < raw_ece
    assert report["isotonic"]["test"]["ece"] < raw_ece
    # Platt 严格单调（a > 0）不改变排序：AUC 与原始分一致。
    assert abs(report["platt"]["test"]["roc_auc"] - report["raw"]["test"]["roc_auc"]) < 1e-9
    # Isotonic 会把不同原始分合并成同一值（产生并列），AUC 可能变化，不作相等断言。


def test_isotonic_duplicate_scores_weighted_mean():
    """重复分数必须聚合成一个分组做加权均值，不能按标签顺序拆块导致取到第一块。"""
    model = calibrate.fit_isotonic([0, 1], [0.5, 0.5])
    assert abs(model.transform(0.5) - 0.5) < 1e-9
    # 重复分数 + 多个不同分组的加权保序：两组均值相同（0.5 / 0.5），都映射到 0.5
    model2 = calibrate.fit_isotonic([0, 1, 1, 0], [0.2, 0.2, 0.8, 0.8])
    assert abs(model2.transform(0.2) - 0.5) < 1e-9
    assert abs(model2.transform(0.8) - 0.5) < 1e-9
    # 单调非降 + 端点外推
    values = [model2.transform(p) for p in [0.0, 0.2, 0.5, 0.8, 1.0]]
    assert values == sorted(values)


def test_isotonic_fixture_duplicates_end_to_end():
    """夹具端到端：原始分大量重复，拟合后再在 calib 上取值，均值应回到实际正例率。"""
    fixture = data.generate()
    ctr_table = pctr.fit_ctr(fixture.train_log)
    cvr_table = pctr.fit_cvr([row for row in fixture.train_log if row["clicked"] == 1])
    calib = pctr.score_rows(fixture.calib_log, ctr_table, cvr_table)
    labels = [int(row["clicked"]) for row in calib]
    probs = [float(row["pctr_raw"]) for row in calib]
    assert len(set(probs)) < len(probs)  # 确认夹具确实有大量重复原始分
    model = calibrate.fit_isotonic(labels, probs)
    preds = [model.transform(p) for p in probs]
    mean_pred = sum(preds) / len(preds)
    actual_rate = sum(labels) / len(labels)
    assert abs(mean_pred - actual_rate) < 1e-6
    # 同一原始分必须映射到同一个值
    by_score: dict[float, set[float]] = {}
    for score, pred in zip(probs, preds):
        by_score.setdefault(score, set()).add(pred)
    assert all(len(values) == 1 for values in by_score.values())


def test_isotonic_is_monotonic_and_deterministic():
    labels = [0, 1, 1, 0, 1, 0]
    probs = [0.1, 0.2, 0.5, 0.6, 0.9, 0.95]
    first = calibrate.fit_isotonic(labels, probs)
    second = calibrate.fit_isotonic(labels, probs)
    assert first == second
    values = [first.transform(p) for p in probs]
    assert values == sorted(values)


def test_platt_monotonic_with_positive_slope():
    labels = [0, 0, 1, 1, 0, 1, 1, 0]
    probs = [0.05, 0.1, 0.4, 0.5, 0.2, 0.8, 0.7, 0.3]
    model = calibrate.fit_platt(labels, probs)
    assert model.a > 0
    values = [model.transform(p) for p in sorted(probs)]
    assert values == sorted(values)


def test_business_threshold_selected_on_calib_only():
    labels = [0, 0, 1, 1, 0, 1, 1, 0, 1, 0]
    probs = [0.05, 0.1, 0.7, 0.8, 0.2, 0.65, 0.9, 0.15, 0.75, 0.3]
    result = calibrate.select_business_threshold(labels, probs)
    best = result["best"]
    assert 0.3 < best["threshold"] <= 0.65
    assert best["total_cost"] == 0.0
    assert best["total_cost"] <= min(row["total_cost"] for row in result["grid"]) + 1e-9


def test_ecpm_formula_cpc_and_cpa():
    assert abs(auction.ecpm(0.05, 1.0, "cpc") - 50.0) < 1e-9
    assert abs(auction.ecpm(0.05, 4.0, "cpa", pcvr=0.25) - 50.0) < 1e-9
    try:
        auction.ecpm(0.05, 1.0, "cpm")
        raise AssertionError("未知计费方式应报错")
    except ValueError:
        pass


def test_gfp_and_gsp_payments():
    candidates = [
        auction.Candidate("AD001", "ADV001", "cpc", 1.0, 0.05, 0.1),  # eCPM 50
        auction.Candidate("AD002", "ADV002", "cpc", 0.6, 0.05, 0.1),  # eCPM 30
    ]
    gfp = auction.run_auction(candidates, mechanism="gfp")
    gsp = auction.run_auction(candidates, mechanism="gsp")
    assert gfp["winner"] == "AD001" and abs(gfp["payment_per_exposure"] - 0.05) < 1e-9
    assert gsp["winner"] == "AD001"
    # 下一位 eCPM=30 → 0.03/次曝光 ÷ 0.05 点击率 = 0.6 每次点击，加 0.01，再乘 0.05
    assert abs(gsp["payment_per_event"] - 0.61) < 1e-9
    assert abs(gsp["payment_per_exposure"] - 0.61 * 0.05) < 1e-9


def test_auction_reserve_price_blocks_low_ecpm():
    candidates = [auction.Candidate("AD001", "ADV001", "cpc", 1.0, 0.05, 0.1)]  # eCPM 50
    outcome = auction.run_auction(candidates, mechanism="gsp", reserve_ecpm=60.0)
    assert outcome["winner"] is None
    assert outcome["reason"] == "no_candidate_above_reserve"
    # 无赢家时仍返回与正常结果一致的键，便于逐轮记录直接取值
    assert outcome["payment_per_event"] == 0.0
    assert outcome["winner_bid"] is None
    assert outcome["winner_adv_id"] is None
    assert outcome["winner_billing"] is None
    assert outcome["winner_ecpm"] == 0.0
    assert outcome["runner_up"] is None
    assert outcome["runner_up_ecpm"] is None
    kept = auction.run_auction(candidates, mechanism="gsp", reserve_ecpm=40.0)
    assert kept["winner"] == "AD001"


def test_auction_cli_high_reserve_with_rounds_out(tmp_path, capsys):
    """保留价高于全部候选 eCPM 时所有请求无赢家，--rounds-out 仍能写出逐轮明细且不报错。"""
    rounds_path = tmp_path / "rounds.json"
    out_path = tmp_path / "auction.json"
    # 夹具最高候选 eCPM 约 117（raw/platt），1000 高于全部候选，确保每个请求都无赢家
    code = b07_main.main(["auction", "--reserve", "1000", "--rounds-out", str(rounds_path), "--out", str(out_path)])
    capsys.readouterr()
    assert code == 0
    payload = json.loads(rounds_path.read_text(encoding="utf-8"))
    for mode in ("raw", "platt"):
        for mechanism in ("gfp", "gsp"):
            records = payload[mode][mechanism]
            assert records  # 逐轮记录不应为空
            assert all(row["winner"] is None for row in records)
            assert all(row["payment_per_event"] == 0.0 for row in records)
            assert all(row["payment_per_exposure"] == 0.0 for row in records)
    summary = json.loads(out_path.read_text(encoding="utf-8"))
    assert summary["rounds_out"] == str(rounds_path)
    assert summary["batch"]["raw"]["gsp"]["served"] == 0


def test_auction_batch_uses_calibration_and_is_deterministic():
    fixture = data.generate()
    stream = data.generate_auction_stream(n_requests=120)
    ctr_table = pctr.fit_ctr(fixture.train_log)
    cvr_table = pctr.fit_cvr([row for row in fixture.train_log if row["clicked"] == 1])
    scores = {
        str(row["ad_id"]): (
            pctr.predict_pctr_pair(ctr_table, str(row["ad_id"]), 1),
            pctr.predict_pcvr_pair(cvr_table, str(row["ad_id"]), 1),
        )
        for row in fixture.ads
    }
    first = auction.auction_batch_summary(stream.requests, scores, mechanism="gsp")
    second = auction.auction_batch_summary(stream.requests, scores, mechanism="gsp")
    assert first == second
    assert first["served"] <= first["requests"]
    assert first["total_revenue"] >= 0.0


def test_budget_strategies_respect_budget_and_are_deterministic():
    fixture = data.generate()
    stream = data.generate_auction_stream()
    plan = budget.build_budget_plan(fixture.advertisers)
    requests = []
    for request in stream.requests:
        rows = []
        for row in request["candidates"]:
            rows.append({**row, "pctr": row["true_pctr"], "pcvr": row["true_pcvr"]})
        requests.append({**request, "candidates": rows})
    results = {
        strategy: budget.simulate_budget(requests, plan, strategy=strategy, mechanism="gsp")
        for strategy in budget.STRATEGIES
    }
    for strategy, result in results.items():
        assert result["strategy"] == strategy
        assert result["total_spend"] <= result["total_budget"] + 1e-6
        assert result["total_spend"] >= 0.0
        for adv_id, row in result["by_advertiser"].items():
            assert row["spend"] <= row["budget"] + 1e-6
        repeated = budget.simulate_budget(requests, plan, strategy=strategy, mechanism="gsp")
        assert repeated == result
    assert results["freq_cap"]["skipped_freq"] > 0


def test_metrics_common_package_and_local_calibration_bins():
    assert metrics.COMMON_METRICS_PATH.exists()
    labels = [0, 0, 1, 1]
    probs = [0.1, 0.2, 0.8, 0.9]
    assert metrics.roc_auc_score(labels, probs) == 1.0
    summary = metrics.classification_summary(labels, probs, threshold=0.5)
    assert summary["confusion"]["tp"] == 2 and summary["confusion"]["tn"] == 2
    assert summary["metrics"]["log_loss"] > 0.0
    binned = metrics.calibration_bins(labels, probs, n_bins=5)
    assert binned["n"] == 4 and binned["ece"] >= 0.0 and binned["brier"] >= 0.0
    assert metrics.log_loss([1], [0.0]) == -math.log(1e-12)


def test_exposure_concentration():
    result = metrics.exposure_concentration({"AD001": 8, "AD002": 2})
    assert abs(result["hhi"] - (0.64 + 0.04)) < 1e-9
    assert result["top1_share"] == 0.8
    assert metrics.exposure_concentration({})["active_ads"] == 0


def test_cli_check_passes(capsys):
    code = b07_main.main(["check"])
    captured = capsys.readouterr()
    assert code == 0
    assert '"status": "pass"' in captured.out
    assert "不是数据集" in captured.out


def test_fixture_declaration_and_no_network_imports():
    names = ("data.py", "pctr.py", "calibrate.py", "auction.py", "budget.py", "metrics.py")
    for name in names:
        text = (BASE / name).read_text(encoding="utf-8")
        assert "不是数据集" in text
    sources = "\n".join((BASE / name).read_text(encoding="utf-8") for name in (*names, "main.py"))
    for banned in ("requests", "urllib.request", "http.client", "socket", "googleads", "facebook_business"):
        assert f"import {banned}" not in sources
        assert f"from {banned}" not in sources


def test_no_banned_terms_in_sources():
    names = ("data.py", "pctr.py", "calibrate.py", "auction.py", "budget.py", "metrics.py", "main.py")
    sources = "\n".join((BASE / name).read_text(encoding="utf-8") for name in names)
    for term in ("显然", "易得", "众所周知", "模型回归评测"):
        assert term not in sources
