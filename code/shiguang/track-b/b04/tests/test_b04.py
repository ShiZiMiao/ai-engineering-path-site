"""b04 软件测试：合成数据、注册表、特征双路径、一致性、时点联结、在线学习。

夹具是运行时生成的合成演示/测试夹具，不是数据集；不用于业务读数/不进入案例圣经。
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
if str(BASE) not in sys.path:
    sys.path.insert(0, str(BASE))

import pytest  # noqa: E402

import consistency  # noqa: E402
import data  # noqa: E402
import features  # noqa: E402
import main as b04_main  # noqa: E402
import metrics  # noqa: E402
import online_learning  # noqa: E402
import online_store  # noqa: E402
import point_in_time  # noqa: E402
import registry  # noqa: E402


def test_data_reproducible_and_prefixed():
    first = data.generate()
    second = data.generate()
    assert first.events == second.events
    assert first.samples == second.samples
    assert len(first.events) > 0 and len(first.samples) > 0
    assert all(row["user_id"].startswith("U") for row in first.events)
    assert all(row["item_id"].startswith("P") for row in first.events)
    assert all(row["event_id"].startswith("E") for row in first.events)
    assert all(row["sample_id"].startswith("S") for row in first.samples)
    assert all(row["label_time"] > row["sample_time"] for row in first.samples)


def test_data_has_no_registered_prefixes():
    demo = data.generate()
    ids = [row["event_id"] for row in demo.events] + [row["user_id"] for row in demo.events]
    ids += [row["sample_id"] for row in demo.samples]
    for prefix in ("BU0", "BI0", "LE0", "KB0", "RQ0"):
        assert not any(value.startswith(prefix) for value in ids)


def test_registry_validates_and_rejects_duplicates():
    reg = registry.default_registry()
    assert reg.validate() == []
    assert len(reg.names()) == 3
    with pytest.raises(ValueError):
        reg.register(reg.get("user_click_count_6h"))
    bad = registry.FeatureDefinition(
        name="bad_feature",
        entity="shop",
        value_type="text",
        window_seconds=0,
        event_types=(),
        default=0,
        ttl_seconds=-1,
        refresh="manual",
        version="",
        owner="",
    )
    reg.register(bad)
    errors = reg.validate()
    assert errors and any("bad_feature" in item for item in errors)


def test_log_loss_matches_manual_value():
    loss = metrics.log_loss([1, 0], [0.8, 0.2])
    expected = -(math.log(0.8) + math.log(0.8)) / 2
    assert loss == pytest.approx(expected, rel=1e-9)
    with pytest.raises(ValueError):
        metrics.log_loss([], [])


def test_roc_auc_reuses_common_alias_only():
    assert metrics.roc_auc_score([0, 1], [0.1, 0.9]) == 1.0
    assert metrics.roc_auc_score([1, 1], [0.1, 0.9]) is None
    assert metrics.__name__ == "metrics"
    assert sys.modules["common_eval_metrics"].__name__ == "common_eval_metrics"
    common_path = Path(metrics.COMMON_EVALUATION) / "metrics.py"
    assert common_path.exists()
    assert not hasattr(metrics, "ranking_metrics")  # 只复用需要的接口，不复制公共包


def test_window_semantics_half_open_and_no_future():
    reg = registry.default_registry()
    events = [
        {"event_id": "E1", "user_id": "U001", "item_id": "P001", "event_type": "click", "event_time": 1000},
        {"event_id": "E2", "user_id": "U001", "item_id": "P001", "event_type": "click", "event_time": 1000 - 21600},
        {"event_id": "E3", "user_id": "U001", "item_id": "P001", "event_type": "click", "event_time": 1001},
    ]
    query = features.Query(user_id="U001", item_id="P001", t=1000)
    row = features.offline_snapshots(reg, events, [query])[0]
    # 6h 窗口：(1000-21600, 1000] 只含 E1；边界 E2 与未来 E3 都不计入
    assert row["user_click_count_6h"] == 1
    # 24h 窗口：E1 与 E2 都在窗口内
    assert row["user_event_count_24h"] == 2
    online = features.streaming_snapshots(reg, events, [query])[0]
    assert online == row


def test_consistency_baseline_and_injected_skews():
    reg = registry.default_registry()
    demo = data.generate()
    queries = consistency.make_queries(demo.samples)
    baseline = consistency.check_consistency(reg, demo.events, queries)
    assert baseline["consistency_rate"] == 1.0
    assert baseline["mismatches_count"] == 0
    window = consistency.check_consistency(reg, demo.events, queries, offline_skew="window")
    assert window["mismatches_count"] > 0 and window["consistency_rate"] < 1.0
    default = consistency.check_consistency(reg, demo.events, queries, offline_skew="default")
    assert default["mismatches_count"] > 0
    timezone = consistency.check_consistency(reg, demo.events, queries, offline_skew="timezone")
    assert timezone["mismatches_count"] > 0
    fixed = consistency.check_consistency(reg, demo.events, queries, offline_skew="none")
    assert fixed["consistency_rate"] == 1.0
    with pytest.raises(ValueError):
        consistency.compare_snapshots([], [])
    with pytest.raises(ValueError):
        consistency.check_consistency(reg, demo.events, queries, offline_skew="unknown")


def test_point_in_time_as_of_is_leak_free_but_naive_changes():
    reg = registry.default_registry()
    demo = data.generate()
    leak = point_in_time.leak_check(reg, demo.events, demo.samples)
    assert leak["as_of_leak_free"] is True
    assert leak["as_of_future_leaks"] == 0
    assert leak["samples_with_future_events"] > 0
    assert leak["naive_value_changed"] > 0
    auc = point_in_time.compare_feature_auc(
        reg, demo.events, demo.samples, "user_click_count_6h", metrics.roc_auc_score
    )
    assert auc["n_samples"] == len(demo.samples)
    assert auc["note"]


def test_online_store_ttl_and_missing_fallback():
    reg = registry.default_registry()
    store = online_store.InMemoryOnlineStore(reg)
    values = {"user_click_count_6h": 5, "user_event_count_24h": 9, "item_click_count_6h": 2}
    online_store.write_from_computer(store, reg, values, "U001", "P001", 1000)
    stored, meta = online_store.read_stored_features(store, reg, "U001", "P001", 1000)
    assert stored == values
    assert meta == {"missing": [], "expired": []}
    # TTL：user_click_count_6h 与 item_click_count_6h 的 ttl=12h，超时后过期回退默认 0 并标记
    stored_late, meta_late = online_store.read_stored_features(store, reg, "U001", "P001", 1000 + 13 * 3600)
    assert stored_late["user_click_count_6h"] == 0
    assert stored_late["item_click_count_6h"] == 0
    assert "user_click_count_6h" in meta_late["expired"]
    assert "item_click_count_6h" in meta_late["expired"]
    # ttl=24h 的 user_event_count_24h 尚未过期
    assert stored_late["user_event_count_24h"] == 9
    # 缺失实体：全部回退默认值
    stored_missing, meta_missing = online_store.read_stored_features(store, reg, "U999", "P999", 1000)
    assert all(value == 0 for value in stored_missing.values())
    assert len(meta_missing["missing"]) == 3


def test_online_learning_reproducible_and_pairs_predict_time_snapshots():
    reg = registry.default_registry()
    demo = data.generate()
    snapshots = b04_main._build_snapshots(reg, demo.events, demo.samples)
    online = online_learning.run_online_learning(reg, demo.samples, snapshots, mode="online")
    again = online_learning.run_online_learning(reg, demo.samples, snapshots, mode="online")
    periodic = online_learning.run_online_learning(reg, demo.samples, snapshots, mode="periodic")
    assert online == again
    assert online.mode == "online" and periodic.mode == "periodic"
    assert online.n_samples == len(demo.samples) == periodic.n_samples
    assert online.update_count > 0
    assert online.auc is None or 0.0 <= online.auc <= 1.0
    assert online.log_loss is not None and online.log_loss > 0.0
    assert periodic.log_loss is not None and periodic.log_loss > 0.0
    check = online_learning.snapshot_consistency_check(online)
    assert check["snapshot_pairing_ok"] is True
    assert check["violations"] == 0
    with pytest.raises(ValueError):
        online_learning.run_online_learning(reg, demo.samples, snapshots, mode="unknown")


def test_online_learning_rejects_wrong_snapshot_time():
    reg = registry.default_registry()
    demo = data.generate()
    snapshots = b04_main._build_snapshots(reg, demo.events, demo.samples)
    first_id = str(demo.samples[0]["sample_id"])
    broken = dict(snapshots)
    bad_snapshot = dict(broken[first_id])
    bad_snapshot["at"] = int(bad_snapshot["at"]) + 1
    broken[first_id] = bad_snapshot
    with pytest.raises(ValueError):
        online_learning.run_online_learning(reg, demo.samples, broken, mode="online")
    with pytest.raises(KeyError):
        online_learning.run_online_learning(reg, demo.samples, {}, mode="online")


def test_cli_check_passes_and_writes_json(tmp_path: Path):
    out = tmp_path / "check.json"
    code = b04_main.main(["check", "--out", str(out)])
    assert code == 0
    text = out.read_text(encoding="utf-8")
    payload = json.loads(text)
    assert payload["status"] == "pass"
    assert "不是数据集" in text
    assert payload["checks"]["baseline_consistency_perfect"] is True
    assert payload["checks"]["window_skew_detected"] is True
    assert payload["checks"]["as_of_leak_free"] is True
    assert payload["checks"]["online_snapshot_pairing_ok"] is True


def test_no_banned_terms_in_module_docs():
    for name in (
        "data.py",
        "registry.py",
        "features.py",
        "online_store.py",
        "consistency.py",
        "point_in_time.py",
        "metrics.py",
        "online_learning.py",
        "main.py",
    ):
        text = (BASE / name).read_text(encoding="utf-8")
        assert "模型回归评测" not in text
        assert "不是数据集" in text
