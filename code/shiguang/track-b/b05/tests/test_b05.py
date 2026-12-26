"""b05 软件测试：合成曝光/行为数据、负样本采样与时间窗、双塔召回、DIN、多目标、CLI。

夹具是运行时生成的合成演示/测试夹具，不是数据集；不用于业务读数/不进入案例圣经。
模型测试都用极小轮次只验证链路、掩码与可复现，不对模型效果下结论。
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
if str(BASE) not in sys.path:
    sys.path.insert(0, str(BASE))

import pytest  # noqa: E402
import torch  # noqa: E402

import data  # noqa: E402
import main as b05_main  # noqa: E402
import metrics  # noqa: E402
import multitask  # noqa: E402
import negatives  # noqa: E402
import sequence_model  # noqa: E402
import two_tower  # noqa: E402


def test_data_reproducible_and_prefixed():
    first = data.generate()
    second = data.generate()
    assert first.exposures == second.exposures
    assert first.behaviors == second.behaviors
    assert len(first.exposures) > 0 and len(first.behaviors) > 0
    assert all(row["exposure_id"].startswith("X") for row in first.exposures)
    assert all(row["event_id"].startswith("H") for row in first.behaviors)
    assert all(row["user_id"].startswith("U") for row in first.exposures)
    assert all(row["item_id"].startswith("P") for row in first.exposures)


def test_data_has_no_registered_prefixes():
    demo = data.generate()
    ids = [row["exposure_id"] for row in demo.exposures] + [row["event_id"] for row in demo.behaviors]
    ids += [row["user_id"] for row in demo.exposures] + [row["item_id"] for row in demo.exposures]
    for prefix in ("BU0", "BI0", "LE0", "KB0", "RQ0"):
        assert not any(value.startswith(prefix) for value in ids)


def test_exposure_fields_and_time_split():
    demo = data.generate()
    for row in demo.exposures:
        assert {
            "exposure_time",
            "position",
            "clicked",
            "converted",
            "convert_known",
            "convert_delay_seconds",
            "dwell_seconds",
        } <= set(row)
        if row["exposure_time"] < data.TRAIN_CUTOFF:
            assert row["split"] == "train"
        else:
            assert row["split"] == "val"
        if row["clicked"] == 0:
            assert row["converted"] == 0 and row["dwell_seconds"] == 0.0
        if row["converted"] is None:
            assert row["convert_known"] == 0
    known = [row for row in demo.exposures if row["exposure_time"] >= data.TRAIN_CUTOFF]
    assert known, "val 切分应非空"
    assert any(row["converted"] is None for row in demo.exposures), "应包含缺失/延迟转化"
    assert any(row["convert_delay_seconds"] > 0 for row in demo.exposures), "应包含延迟转化"


def test_negative_strategies_and_diagnostics():
    demo = data.generate()
    neg = negatives.build_negatives(demo.exposures, demo.items, demo.users, "train")
    assert len(neg.positives) > 0
    for name in negatives.STRATEGIES:
        assert name in neg.negatives
        assert len(neg.negatives[name]) > 0
    # random / popularity_downsample 每个正样本抽满 2 条（抽到正商品重抽）
    assert len(neg.negatives["random"]) == 2 * len(neg.positives)
    assert len(neg.negatives["popularity_downsample"]) == 2 * len(neg.positives)
    stats = negatives.nominal_vs_effective(neg.negatives, demo.items)
    assert (
        stats["strategies"]["random"]["hot_item_share"] > stats["strategies"]["popularity_downsample"]["hot_item_share"]
    )
    assert len(neg.negatives["cleaned"]) <= sum(
        len(neg.negatives[name]) for name in ("random", "exposure_unclicked", "in_batch")
    )
    window = negatives.time_window_check(demo.exposures, neg.positives, neg.negatives)
    assert window["train_before_val"] is True
    assert window["future_leak_count"] == 0
    assert window["time_window_aligned"] is True


def test_false_negative_cleaning_removes_clicked_and_same_category():
    demo = data.generate()
    category_by_item = {str(row["item_id"]): int(row["category"]) for row in demo.items}
    clicked = next(
        (row for row in demo.exposures if row["split"] == "train" and row["clicked"] == 1),
        None,
    )
    assert clicked is not None
    user_id = str(clicked["user_id"])
    clicked_item = str(clicked["item_id"])
    pairs = [(user_id, clicked_item, int(clicked["exposure_time"]))]
    kept, removed = negatives.clean_false_negatives(pairs, demo.exposures, category_by_item)
    assert kept == []
    assert removed == 1


def test_time_window_check_accepts_val_split_and_detects_future_leak():
    demo = data.generate()
    val_neg = negatives.build_negatives(demo.exposures, demo.items, demo.users, "val")
    val_window = negatives.time_window_check(demo.exposures, val_neg.positives, val_neg.negatives, split="val")
    assert val_window["future_leak_count"] == 0
    assert val_window["train_label_future_count"] == 0
    assert val_window["time_window_aligned"] is True
    val_row = next(row for row in demo.exposures if row["split"] == "val")
    leaky = {"random": [(str(val_row["user_id"]), str(val_row["item_id"]), int(val_row["exposure_time"]))]}
    window = negatives.time_window_check(demo.exposures, [], leaky, split="train")
    assert window["future_leak_count"] == 1
    assert window["time_window_aligned"] is False


def test_train_convert_labels_arrive_before_cutoff():
    demo = data.generate()
    train_clicked = [row for row in demo.exposures if row["split"] == "train" and row["clicked"] == 1]
    assert train_clicked
    for row in train_clicked:
        if row["convert_known"] == 1:
            assert row["convert_time"] is not None
            assert int(row["convert_time"]) <= data.TRAIN_CUTOFF
    assert any(row["convert_known"] == 0 for row in train_clicked)


def test_fixture_declaration_and_no_network_imports():
    base = Path(__file__).resolve().parents[1]
    sources = ["data.py", "negatives.py", "two_tower.py", "sequence_model.py", "multitask.py"]
    text = "\n".join((base / name).read_text(encoding="utf-8") for name in sources)
    assert "合成演示/测试夹具，不是数据集" in text
    banned = ("import requests", "import httpx", "import socket", "urllib.request", "from requests", "from httpx")
    for name in sources + ["main.py", "metrics.py"]:
        body = (base / name).read_text(encoding="utf-8")
        for term in banned:
            assert term not in body, f"{name} 不应依赖网络：{term}"


def test_no_banned_terms_in_sources():
    base = Path(__file__).resolve().parents[1]
    banned = ("模型回归评测",)
    for name in ("data.py", "negatives.py", "two_tower.py", "sequence_model.py", "multitask.py", "main.py"):
        body = (base / name).read_text(encoding="utf-8")
        for term in banned:
            assert term not in body, f"{name} 含禁用术语：{term}"


def test_sequences_only_use_strict_past():
    demo = data.generate()
    index = data.build_index(demo)
    examples = sequence_model.build_sequences(demo, index, "val")
    assert examples
    assert any(row["has_history"] for row in examples)
    for row in examples:
        assert len(row["seq_ids"]) == sequence_model.MAX_SEQ_LEN
        assert len(row["seq_mask"]) == sequence_model.MAX_SEQ_LEN
        assert len(row["seq_event_times"]) == sequence_model.MAX_SEQ_LEN
        for t, keep in zip(row["seq_event_times"], row["seq_mask"]):
            if keep == 1:
                assert t < row["exposure_time"], "行为事件时间必须严格早于样本曝光时点"


def test_sequence_models_run_and_are_reproducible():
    demo = data.generate()
    first = sequence_model.evaluate_sequence_models(demo, dim=4, epochs=2, seed=5304)
    second = sequence_model.evaluate_sequence_models(demo, dim=4, epochs=2, seed=5304)
    assert [row.model for row in first] == ["no_sequence", "mean_pool", "din"]
    for a, b in zip(first, second):
        assert a.n_val == b.n_val
        assert a.log_loss == pytest.approx(b.log_loss, abs=1e-6)
        if a.auc is not None:
            assert a.auc == pytest.approx(b.auc, abs=1e-6)
    assert all(row.n_train > 0 and row.n_val > 0 for row in first)


def test_din_attention_handles_padding_and_single_position():
    dim = 4
    model = sequence_model.DIN(2, 4, 2, dim=dim)
    model.eval()
    batch = {
        "user": torch.tensor([0]),
        "item": torch.tensor([0]),
        "cat": torch.tensor([0]),
        "pos": torch.tensor([0]),
        "seq_ids": torch.tensor([[1, 2, 0, 0]]),
        "seq_buckets": torch.tensor([[0, 1, 0, 0]]),
        "seq_mask": torch.tensor([[1.0, 1.0, 0.0, 0.0]]),
    }
    with torch.no_grad():
        out = model(batch)
    assert out.shape == (1,)
    assert math.isfinite(float(out.item()))


def test_two_tower_strategies_and_leakage():
    demo = data.generate()
    neg = negatives.build_negatives(demo.exposures, demo.items, demo.users, "train")
    results = two_tower.evaluate_strategies(demo, neg, dim=4, epochs=2, seed=5303)
    assert [row.strategy for row in results] == list(negatives.STRATEGIES)
    assert all(row.n_val_users > 0 for row in results)
    assert all(row.recall_at_k is None or 0.0 <= row.recall_at_k <= 1.0 for row in results)
    assert all(0.0 <= row.hot_share <= 1.0 for row in results)
    leak = two_tower.leakage_demo(demo, neg, k=5, seed=5303)
    assert leak["leaked_val_positives"] > 0
    assert leak["clean"]["recall_at_k"] is not None
    assert leak["future_leak"]["recall_at_k"] is not None


def test_multitask_masks_missing_convert_and_runs():
    demo = data.generate()
    index = data.build_index(demo)
    rows = multitask._build_rows(demo, index, "train")
    mask = rows["convert_mask"]
    assert mask.sum().item() > 0
    assert mask.sum().item() < mask.numel()
    train_rows = [row for row in demo.exposures if row["split"] == "train"]
    missing = [i for i, row in enumerate(train_rows) if row["converted"] is None]
    assert missing
    for i in missing:
        assert mask[i].item() == 0.0
    results = multitask.evaluate_multitask(demo, dim=4, epochs=3, seed=5305)
    assert [row.model for row in results] == ["single_task_ctr", "multitask"]
    multi = results[1]
    assert multi.click_auc is not None
    assert multi.convert_auc is None or 0.0 <= multi.convert_auc <= 1.0
    assert multi.dwell_mae is not None
    assert multi.fusion_weights == multitask.FUSION_WEIGHTS
    single = results[0]
    assert single.convert_auc is None and single.dwell_mae is None


def test_metrics_reuse_common_and_local_functions():
    assert metrics.roc_auc_score([0, 1], [0.1, 0.9]) == pytest.approx(1.0)
    assert metrics.ctr_log_loss([1, 0], [0.9, 0.1]) == pytest.approx(0.1053605, abs=1e-4)
    truth = {"U1": {"P1", "P2"}, "U2": {"P3"}}
    ranked = {"U1": ["P1", "P9"], "U2": ["P8", "P3"]}
    assert metrics.recall_at_k(truth, ranked, k=2) == pytest.approx(0.75)
    assert metrics.popular_share({"U1": ["P1", "P2"]}, {"P1"}) == pytest.approx(0.5)
    assert metrics.rank_correlation([1.0, 2.0, 3.0], [1.0, 2.0, 3.0]) == pytest.approx(1.0)
    assert metrics.topk_overlap(["a", "b", "c"], ["b", "c", "d"], k=2) == pytest.approx(0.5)


def test_cli_check_passes():
    code = b05_main.main(["check"])
    assert code == 0
