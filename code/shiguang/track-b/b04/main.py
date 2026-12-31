"""b04 命令行入口：platform / skew / pit / online / check。

合成演示/测试夹具，不是数据集；不用于业务读数/不进入案例圣经。
退出码：0 成功；1 check 发现失败；2 参数/输入错误。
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

from consistency import check_consistency, make_queries  # noqa: E402
from data import generate  # noqa: E402
from features import offline_snapshots, streaming_snapshots  # noqa: E402
from metrics import roc_auc_score  # noqa: E402
from online_learning import run_online_learning, snapshot_consistency_check  # noqa: E402
from online_store import InMemoryOnlineStore, read_stored_features, write_from_computer  # noqa: E402
from point_in_time import compare_feature_auc, leak_check  # noqa: E402
from registry import default_registry  # noqa: E402

DEFAULT_OUT = BASE / "out"
DATA_NOTE = "合成演示/测试夹具，不是数据集；只作本机复跑，不用于业务读数"


def _write_json(payload: dict[str, Any], path: str | Path) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _emit(payload: dict[str, Any], out: str | None) -> None:
    """始终向终端打印 JSON；指定了 out 时同时写入文件（platform/skew/pit/online 默认写 out/*.json）。"""
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    if out:
        _write_json(payload, out)


def _build_snapshots(
    registry: Any, events: list[dict[str, Any]], samples: list[dict[str, Any]]
) -> dict[str, dict[str, Any]]:
    """按样本时点在线计算特征，并经内存在线存储读写一次，记录预测时快照（特征日志）。"""
    store = InMemoryOnlineStore(registry)
    ordered_samples = sorted(samples, key=lambda row: (int(row["sample_time"]), str(row["sample_id"])))
    queries = make_queries(ordered_samples)
    online_rows = streaming_snapshots(registry, events, queries)
    snapshots: dict[str, dict[str, Any]] = {}
    for sample, row in zip(ordered_samples, online_rows):
        user_id = str(sample["user_id"])
        item_id = str(sample["item_id"])
        t = int(sample["sample_time"])
        write_from_computer(store, registry, row, user_id, item_id, t)
        stored, _meta = read_stored_features(store, registry, user_id, item_id, t)
        # 同一实体在更晚时点会覆盖写入；读回值与本次在线计算不一致时以在线计算值为准
        values = stored if stored == row else row
        snapshots[str(sample["sample_id"])] = {
            "sample_id": str(sample["sample_id"]),
            "values": dict(values),
            "at": t,
        }
        store.log_snapshot(str(sample["sample_id"]), user_id, item_id, values, t)
    return snapshots


def cmd_platform(args: argparse.Namespace) -> int:
    registry = default_registry()
    demo = generate()
    queries = make_queries(demo.samples)
    offline_rows = offline_snapshots(registry, demo.events, queries)
    online_rows = streaming_snapshots(registry, demo.events, queries)
    report = check_consistency(registry, demo.events, queries)
    payload = {
        "note": DATA_NOTE,
        "registry": {
            "n_features": len(registry.all()),
            "features": registry.names(),
            "validation_errors": registry.validate(),
        },
        "n_events": len(demo.events),
        "n_queries": len(queries),
        "sample_offline": offline_rows[0],
        "sample_online": online_rows[0],
        "consistency": report,
    }
    _emit(payload, args.out)
    return 0


def cmd_skew(args: argparse.Namespace) -> int:
    registry = default_registry()
    demo = generate()
    queries = make_queries(demo.samples)
    reports = {
        "baseline": check_consistency(registry, demo.events, queries),
        "window": check_consistency(registry, demo.events, queries, offline_skew="window"),
        "default": check_consistency(registry, demo.events, queries, offline_skew="default"),
        "timezone": check_consistency(registry, demo.events, queries, offline_skew="timezone"),
        "fixed": check_consistency(registry, demo.events, queries, offline_skew="none"),
    }
    summary = {
        name: {"consistency_rate": row["consistency_rate"], "mismatches_count": row["mismatches_count"]}
        for name, row in reports.items()
    }
    details = {
        name: {
            "consistency_rate": reports[name]["consistency_rate"],
            "mismatches_count": reports[name]["mismatches_count"],
            "mismatches": reports[name]["mismatches"],
        }
        for name in ("window", "default", "timezone")
    }
    payload = {"note": DATA_NOTE, "summary": summary, "detail": reports["window"], "details": details}
    _emit(payload, args.out)
    return 0


def cmd_pit(args: argparse.Namespace) -> int:
    registry = default_registry()
    demo = generate()
    leak = leak_check(registry, demo.events, demo.samples)
    auc = compare_feature_auc(registry, demo.events, demo.samples, "user_click_count_6h", roc_auc_score)
    payload = {"note": DATA_NOTE, "leak": leak, "feature_auc": auc}
    _emit(payload, args.out)
    return 0


def cmd_online(args: argparse.Namespace) -> int:
    registry = default_registry()
    demo = generate()
    snapshots = _build_snapshots(registry, demo.events, demo.samples)
    online = run_online_learning(registry, demo.samples, snapshots, mode="online")
    periodic = run_online_learning(registry, demo.samples, snapshots, mode="periodic")
    payload = {
        "note": DATA_NOTE,
        "results": [
            {
                "mode": result.mode,
                "n_samples": result.n_samples,
                "update_count": result.update_count,
                "auc": result.auc,
                "log_loss": result.log_loss,
                "snapshot_check": snapshot_consistency_check(result),
            }
            for result in (online, periodic)
        ],
    }
    _emit(payload, args.out)
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    registry = default_registry()
    demo = generate()
    again = generate()
    queries = make_queries(demo.samples)
    baseline = check_consistency(registry, demo.events, queries)
    window = check_consistency(registry, demo.events, queries, offline_skew="window")
    default = check_consistency(registry, demo.events, queries, offline_skew="default")
    leak = leak_check(registry, demo.events, demo.samples)
    snapshots = _build_snapshots(registry, demo.events, demo.samples)
    online = run_online_learning(registry, demo.samples, snapshots, mode="online")
    periodic = run_online_learning(registry, demo.samples, snapshots, mode="periodic")
    snap_check = snapshot_consistency_check(online)
    checks = {
        "reproducible": demo.events == again.events and demo.samples == again.samples,
        "registry_valid": registry.validate() == [],
        "has_events_and_samples": bool(demo.events) and bool(demo.samples),
        "id_prefix_ok": all(str(row["user_id"]).startswith("U") for row in demo.events)
        and all(str(row["event_id"]).startswith("E") for row in demo.events)
        and all(str(row["sample_id"]).startswith("S") for row in demo.samples),
        "baseline_consistency_perfect": baseline["consistency_rate"] == 1.0,
        "window_skew_detected": window["mismatches_count"] > 0,
        "default_skew_detected": default["mismatches_count"] > 0,
        "as_of_leak_free": leak["as_of_leak_free"] is True,
        "online_snapshot_pairing_ok": snap_check["snapshot_pairing_ok"] is True,
        "online_learning_runs": online.n_samples == len(demo.samples) and periodic.n_samples == len(demo.samples),
    }
    payload = {"note": DATA_NOTE, "status": "pass" if all(checks.values()) else "fail", "checks": checks}
    _emit(payload, args.out)
    return 0 if payload["status"] == "pass" else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="B4 特征平台与实时特征最小演示（合成数据，不是数据集）")
    sub = parser.add_subparsers(dest="command", required=True)

    platform_p = sub.add_parser("platform", help="特征注册表 + 离线/在线双路径特征 + 一致性检查")
    platform_p.add_argument("--out", default=str(DEFAULT_OUT / "platform.json"))
    platform_p.set_defaults(func=cmd_platform)

    skew_p = sub.add_parser("skew", help="一致率检查与偏差注入（window/default/timezone）")
    skew_p.add_argument("--out", default=str(DEFAULT_OUT / "skew.json"))
    skew_p.set_defaults(func=cmd_skew)

    pit_p = sub.add_parser("pit", help="样本时间旅行：as-of 联结 vs 最新快照联结")
    pit_p.add_argument("--out", default=str(DEFAULT_OUT / "pit.json"))
    pit_p.set_defaults(func=cmd_pit)

    online_p = sub.add_parser("online", help="在线 SGD 与周期批量重训对照（延迟标签配预测时快照）")
    online_p.add_argument("--out", default=str(DEFAULT_OUT / "online.json"))
    online_p.set_defaults(func=cmd_online)

    check_p = sub.add_parser("check", help="自检：可复现、注册表、一致性、时点、快照配对")
    check_p.add_argument("--out", default=None)
    check_p.set_defaults(func=cmd_check)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except (ValueError, KeyError, FileNotFoundError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
