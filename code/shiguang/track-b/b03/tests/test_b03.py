"""b03 软件测试：合成数据、阶段指标、LR/FM、四阶段链路、bandit。

夹具是运行时生成的合成演示/测试夹具，不是数据集；不用于业务读数/不进入案例圣经。
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
if str(BASE) not in sys.path:
    sys.path.insert(0, str(BASE))

import pytest  # noqa: E402

import bandit  # noqa: E402
import data  # noqa: E402
import main as b03_main  # noqa: E402
import metrics  # noqa: E402
import models  # noqa: E402
import pipeline  # noqa: E402


def test_data_reproducible_and_prefixed():
    first = data.generate()
    second = data.generate()
    assert first.events == second.events
    assert first.items == second.items
    assert len(first.events) > 0
    assert all(row["user_id"].startswith("U") for row in first.events)
    assert all(row["item_id"].startswith("P") for row in first.events)
    assert all(row["event_id"].startswith("E") for row in first.events)
    assert {row["split"] for row in first.events} == {"train", "val"}


def test_data_has_no_registered_prefixes():
    demo = data.generate()
    ids = [row["event_id"] for row in demo.events] + [row["user_id"] for row in demo.events]
    for prefix in ("BU0", "BI0", "LE0", "KB0", "RQ0"):
        assert not any(value.startswith(prefix) for value in ids)


def test_ctr_log_loss_matches_manual_value():
    loss = metrics.ctr_log_loss([1, 0], [0.8, 0.2])
    expected = -(math.log(0.8) + math.log(0.8)) / 2
    assert loss == pytest.approx(expected, rel=1e-9)


def test_stage_metrics_on_toy_examples():
    relevant = {"U1": {"P1"}, "U2": {"P2"}}
    candidates = {"U1": ["P1", "P3"], "U2": ["P4", "P5"]}
    assert metrics.candidate_hit_rate(relevant, candidates) == pytest.approx(0.5)
    assert metrics.compression_ratio(40, 10) == pytest.approx(4.0)
    assert metrics.compression_ratio(40, 0) is None
    final = {"U1": ["P1", "P2"], "U2": ["P1", "P2"]}
    assert metrics.coverage(final, 4) == pytest.approx(0.5)
    categories = {"P1": 0, "P2": 1}
    assert metrics.diversity(final, categories) == pytest.approx(1.0)
    assert metrics.candidate_hit_rate({}, {}) is None
    assert metrics.coverage({}, 0) is None


def test_feature_indexer_maps_known_and_unknown_values():
    rows = [
        {"user_id": "U1", "item_id": "P1", "category": "0", "price_band": "1", "position": "1"},
        {"user_id": "U2", "item_id": "P2", "category": "1", "price_band": "2", "position": "2"},
    ]
    indexer = models.FeatureIndexer(["user_id", "category"]).fit(rows)
    assert indexer.transform(rows[0])
    assert indexer.transform({"user_id": "U9", "category": "9"}) == []


def test_lr_and_fm_train_on_small_synthetic_rows():
    rows = [
        {"user_id": "U1", "item_id": "P1", "category": "0", "price_band": "0", "position": "1", "clicked": "1"},
        {"user_id": "U1", "item_id": "P2", "category": "1", "price_band": "1", "position": "2", "clicked": "0"},
        {"user_id": "U2", "item_id": "P1", "category": "0", "price_band": "0", "position": "3", "clicked": "1"},
        {"user_id": "U2", "item_id": "P2", "category": "1", "price_band": "1", "position": "1", "clicked": "0"},
    ]
    for model in (models.LogisticRegression(), models.FM()):
        result = models.evaluate_ctr(model, rows, rows, pipeline.FIELDS)
        assert result["auc"] is not None
        assert 0.0 <= result["log_loss"] <= 5.0
        assert result["train_seconds"] is not None and result["train_seconds"] >= 0


def test_ranking_counts_missed_relevant_items_in_denominator():
    users = [{"user_id": "U1"}, {"user_id": "U2"}]
    relevant = {"U1": {"P1", "P2"}, "U2": {"P3"}}
    final = {"U1": ["P9", "P1"], "U2": ["P9", "P8"]}
    ranking = pipeline._ranking(users, final, relevant)
    # U1 两个点击项只返回 P1 且排第 2（Recall@5 = 1/2，MRR = 1/2）；U2 一个点击项完全没返回（MRR 记 0）
    assert ranking["evaluated_users"] == 2
    assert ranking["final_hit_users"] == 1
    assert ranking["recall_at_k"] == pytest.approx(0.25)
    assert ranking["ndcg_at_k"] is not None
    assert ranking["mrr"] == pytest.approx(0.25)
    none_hit = pipeline._ranking(users, {"U1": ["P9"], "U2": ["P9"]}, relevant)
    assert none_hit["recall_at_k"] == pytest.approx(0.0)
    assert none_hit["ndcg_at_k"] == pytest.approx(0.0)
    assert none_hit["mrr"] == pytest.approx(0.0)


def test_chain_end_to_end_and_fault_changes_metrics():
    normal = pipeline.run_chain()
    recall = normal["ranking"]["recall_at_k"]
    ndcg = normal["ranking"]["ndcg_at_k"]
    # 召回漏项计入分母：整体 Recall@K 不能恒为 1，final 命中用户数 <= 被评估用户数
    assert recall is not None and 0.0 < recall < 1.0
    assert ndcg is not None and 0.0 < ndcg < 1.0
    assert normal["ranking"]["final_hit_users"] <= normal["ranking"]["evaluated_users"]
    assert normal["stages"]["final_slots_total"] > 0
    assert normal["stages"]["fine_scored_total"] == normal["stages"]["coarse_candidates_total"]
    assert normal["stages"]["coarse_compression_ratio"] >= 1.0
    assert normal["coverage"] is not None and 0.0 <= normal["coverage"] <= 1.0
    kill = pipeline.run_chain(fault="kill_new_items")
    assert kill["new_item_exposure"] == 0
    assert normal["new_item_exposure"] >= 0
    drop = pipeline.run_chain(fault="popularity_only")
    assert drop["stages"]["recall_candidates_total"] < normal["stages"]["recall_candidates_total"]
    # 召回只剩热度一路时：阶段命中率/覆盖率/候选池明显下降（召回漏）；整体 Recall@K/NDCG@K 在 final top-5 上只作辅助
    assert drop["stage_hit_rate"]["recall"] < normal["stage_hit_rate"]["recall"]
    assert drop["coverage"] < normal["coverage"]
    assert drop["new_item_share"] == 0.0
    assert kill["new_item_share"] == 0.0
    assert kill["stage_hit_rate"]["recall"] == normal["stage_hit_rate"]["recall"]
    assert drop["ranking"]["recall_at_k"] is not None and drop["ranking"]["recall_at_k"] < 1.0
    assert drop["ranking"]["ndcg_at_k"] is not None and drop["ranking"]["ndcg_at_k"] < 1.0
    assert drop["ranking"]["final_hit_users"] <= drop["ranking"]["evaluated_users"]
    assert 0.0 <= normal["ranking"]["mrr"] <= 1.0


def test_bandit_reproducible_and_strategies_differ():
    eps = bandit.run_bandit("eps_greedy")
    eps_again = bandit.run_bandit("eps_greedy")
    th = bandit.run_bandit("thompson")
    assert eps == eps_again
    assert th == bandit.run_bandit("thompson")
    assert eps["total_reward"] >= 0 and th["total_reward"] >= 0
    assert eps["strategy"] == "eps_greedy" and th["strategy"] == "thompson"
    with pytest.raises(ValueError):
        bandit.run_bandit("unknown")


def test_cli_check_passes_and_writes_json(tmp_path: Path):
    out = tmp_path / "check.json"
    code = b03_main.main(["check", "--out", str(out)])
    assert code == 0
    text = out.read_text(encoding="utf-8")
    assert '"status": "pass"' in text
    assert "不是数据集" in text
    payload = __import__("json").loads(text)
    assert payload["checks"]["ranking_not_trivial"] is True
    assert payload["checks"]["fault_popularity_lowers_stage_hit"] is True


def test_no_banned_terms_in_module_docs():
    for name in ("data.py", "metrics.py", "models.py", "pipeline.py", "bandit.py", "main.py"):
        text = (BASE / name).read_text(encoding="utf-8")
        assert "模型回归评测" not in text
        assert "不是数据集" in text
