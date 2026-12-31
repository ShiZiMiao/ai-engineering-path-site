"""b05 命令行入口：seq / neg / tower / multitask / check。

合成演示/测试夹具，不是数据集；不用于业务读数、不进入案例圣经。
退出码：0 成功；1 check 发现失败；2 参数/输入错误。
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path
from typing import Any

BASE = Path(__file__).resolve().parent
if str(BASE) not in sys.path:
    sys.path.insert(0, str(BASE))

from data import GEN_SEED, TRAIN_CUTOFF, build_index, generate  # noqa: E402
from multitask import evaluate_multitask  # noqa: E402
from negatives import (  # noqa: E402
    STRATEGIES,
    build_negatives,
    nominal_vs_effective,
    time_window_check,
)
from sequence_model import evaluate_sequence_models  # noqa: E402
from two_tower import evaluate_strategies, leakage_demo  # noqa: E402

DEFAULT_OUT = BASE / "out"
DATA_NOTE = "合成演示/测试夹具，不是数据集；只作本机复跑，不用于业务读数"


def _write_json(payload: dict[str, Any], path: str | Path) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _emit(payload: dict[str, Any], out: str | None) -> None:
    """始终向终端打印 JSON；指定了 out 时同时写入文件。"""
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    if out:
        _write_json(payload, out)


def cmd_seq(args: argparse.Namespace) -> int:
    demo = generate()
    results = [asdict(row) for row in evaluate_sequence_models(demo)]
    payload = {
        "note": DATA_NOTE,
        "seed": GEN_SEED,
        "experiment": "DIN vs no_sequence vs mean_pool（同一合成数据、同一时间切分）",
        "results": results,
    }
    _emit(payload, args.out)
    return 0


def cmd_neg(args: argparse.Namespace) -> int:
    demo = generate()
    neg = build_negatives(demo.exposures, demo.items, demo.users, "train")
    payload = {
        "note": DATA_NOTE,
        "strategies": list(STRATEGIES),
        "n_positives": len(neg.positives),
        "false_negatives_removed": neg.false_negatives_removed,
        "sampling_bias": nominal_vs_effective(neg.negatives, demo.items),
        "time_window": time_window_check(demo.exposures, neg.positives, neg.negatives),
    }
    _emit(payload, args.out)
    return 0


def cmd_tower(args: argparse.Namespace) -> int:
    demo = generate()
    neg = build_negatives(demo.exposures, demo.items, demo.users, "train")
    results = [asdict(row) for row in evaluate_strategies(demo, neg)]
    leak = leakage_demo(demo, neg)
    payload = {
        "note": DATA_NOTE,
        "seed": GEN_SEED,
        "evaluate": "train 负样本策略 → 精确 top-K（全量点积，不建 ANN 索引）在 val 曝光上评估",
        "results": results,
        "time_window_leak_demo": leak,
    }
    _emit(payload, args.out)
    return 0


def cmd_multitask(args: argparse.Namespace) -> int:
    demo = generate()
    results = [asdict(row) for row in evaluate_multitask(demo)]
    payload = {
        "note": DATA_NOTE,
        "seed": GEN_SEED,
        "experiment": "单目标 CTR vs 共享底层三目标（点击/转化/停留时长）；融合分固定权重为教学演示",
        "results": results,
    }
    _emit(payload, args.out)
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    demo = generate()
    again = generate()
    index = build_index(demo)
    neg = build_negatives(demo.exposures, demo.items, demo.users, "train")
    window = time_window_check(demo.exposures, neg.positives, neg.negatives)
    bias = nominal_vs_effective(neg.negatives, demo.items)
    missing_convert = sum(1 for row in demo.exposures if int(row["clicked"]) == 1 and int(row["convert_known"]) == 0)
    delayed_convert = sum(
        1 for row in demo.exposures if row["convert_time"] is not None and int(row["convert_delay_seconds"]) > 0
    )
    seq_results = evaluate_sequence_models(demo, dim=4, epochs=2)
    tower_results = evaluate_strategies(demo, neg, dim=4, epochs=2)
    multitask_results = evaluate_multitask(demo, dim=4, epochs=2)

    checks = {
        "reproducible": demo.exposures == again.exposures and demo.behaviors == again.behaviors,
        "has_exposures_behaviors": bool(demo.exposures) and bool(demo.behaviors),
        "id_prefix_ok": all(str(row["exposure_id"]).startswith("X") for row in demo.exposures)
        and all(str(row["event_id"]).startswith("H") for row in demo.behaviors),
        "split_time_order": all(
            row["split"] == ("train" if int(row["exposure_time"]) < TRAIN_CUTOFF else "val") for row in demo.exposures
        )
        and window["train_before_val"],
        "all_strategies_present": all(len(neg.negatives[name]) > 0 for name in STRATEGIES),
        "time_window_aligned": window["time_window_aligned"],
        "has_delayed_or_missing_convert": missing_convert > 0 and delayed_convert > 0,
        "hot_share_higher_for_random_than_downsample": (
            bias["strategies"]["random"]["hot_item_share"]
            > bias["strategies"]["popularity_downsample"]["hot_item_share"]
        ),
        "seq_models_run": len(seq_results) == 3 and all(row.n_train > 0 and row.n_val > 0 for row in seq_results),
        "tower_runs": len(tower_results) == len(STRATEGIES) and all(row.n_val_users > 0 for row in tower_results),
        "multitask_runs": len(multitask_results) == 2 and multitask_results[1].click_auc is not None,
        "negatives_cleaned_smaller": len(neg.negatives["cleaned"])
        <= sum(len(neg.negatives[name]) for name in ("random", "exposure_unclicked", "in_batch")),
        "index_complete": len(index["user_ids"]) == len(demo.users) and len(index["item_ids"]) == len(demo.items),
    }
    payload = {"note": DATA_NOTE, "status": "pass" if all(checks.values()) else "fail", "checks": checks}
    _emit(payload, args.out)
    return 0 if payload["status"] == "pass" else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="B5 推荐模型进阶最小演示（合成数据，不是数据集）")
    sub = parser.add_subparsers(dest="command", required=True)

    seq_p = sub.add_parser("seq", help="DIN 与无序列/平均池化基线对照")
    seq_p.add_argument("--out", default=str(DEFAULT_OUT / "seq.json"))
    seq_p.set_defaults(func=cmd_seq)

    neg_p = sub.add_parser("neg", help="四类负样本来源与假负例清洗、采样偏差与时间窗检查")
    neg_p.add_argument("--out", default=str(DEFAULT_OUT / "neg.json"))
    neg_p.set_defaults(func=cmd_neg)

    tower_p = sub.add_parser("tower", help="双塔向量召回（精确 top-K）与负样本策略对照")
    tower_p.add_argument("--out", default=str(DEFAULT_OUT / "tower.json"))
    tower_p.set_defaults(func=cmd_tower)

    mt_p = sub.add_parser("multitask", help="共享底层三目标与单目标 CTR 对照")
    mt_p.add_argument("--out", default=str(DEFAULT_OUT / "multitask.json"))
    mt_p.set_defaults(func=cmd_multitask)

    check_p = sub.add_parser("check", help="自检：可复现、时间窗、负样本策略、序列链路")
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
