"""b03 命令行入口：chain / models / bandit / check。

合成演示/测试夹具，不是数据集；不用于业务读数/不进入案例圣经。
所有阈值/seed 来自代码内固定参数（data.GEN_SEED 等），不写默认值到输出。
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

from bandit import run_bandit  # noqa: E402
from data import generate  # noqa: E402
from models import FM, LogisticRegression, evaluate_ctr  # noqa: E402
from pipeline import FIELDS, run_chain  # noqa: E402

DEFAULT_OUT = BASE / "out"


def _write_json(data: dict[str, Any], path: str | Path) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _print_json(data: dict[str, Any]) -> None:
    print(json.dumps(data, ensure_ascii=False, indent=2))


def cmd_chain(args: argparse.Namespace) -> int:
    report = run_chain(fault=args.fault, model_name=args.model)
    if args.out:
        _write_json(report, args.out)
    else:
        _print_json(report)
    return 0


def _ctr_rows(events: list[dict[str, Any]]) -> list[dict[str, str]]:
    return [
        {
            "user_id": row["user_id"],
            "item_id": row["item_id"],
            "category": str(row["category"]),
            "price_band": str(row["price_band"]),
            "position": str(row["position"]),
            "clicked": str(row["clicked"]),
        }
        for row in events
    ]


def cmd_models(args: argparse.Namespace) -> int:
    demo = generate()
    train = _ctr_rows([row for row in demo.events if row["split"] == "train"])
    val = _ctr_rows([row for row in demo.events if row["split"] == "val"])
    results = [
        evaluate_ctr(LogisticRegression(), train, val, FIELDS),
        evaluate_ctr(FM(), train, val, FIELDS),
    ]
    payload = {
        "note": "合成演示/测试夹具，不是数据集；只作本机复跑，不用于业务读数/不报模型排名",
        "results": results,
    }
    if args.out:
        _write_json(payload, args.out)
    else:
        _print_json(payload)
    return 0


def cmd_bandit(args: argparse.Namespace) -> int:
    results = [run_bandit("eps_greedy"), run_bandit("thompson")]
    payload = {
        "note": "合成演示/测试夹具，不是数据集；只作本机复跑，不用于业务读数",
        "results": results,
    }
    if args.out:
        _write_json(payload, args.out)
    else:
        _print_json(payload)
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    demo = generate()
    demo_again = generate()
    normal = run_chain()
    popularity_only = run_chain(fault="popularity_only")
    kill_new_items = run_chain(fault="kill_new_items")
    recall = normal["ranking"]["recall_at_k"]
    normal_recall_hit = normal["stage_hit_rate"]["recall"]
    drop_recall_hit = popularity_only["stage_hit_rate"]["recall"]
    checks = {
        "reproducible": demo.events == demo_again.events and demo.items == demo_again.items,
        "has_events": len(demo.events) > 0,
        "id_prefix_ok": all(row["user_id"].startswith("U") for row in demo.events)
        and all(row["item_id"].startswith("P") for row in demo.events)
        and all(row["event_id"].startswith("E") for row in demo.events),
        "splits_present": {row["split"] for row in demo.events} == {"train", "val"},
        "ranking_not_trivial": recall is not None
        and 0.0 <= recall < 1.0
        and normal["ranking"]["final_hit_users"] < normal["ranking"]["evaluated_users"],
        "fault_popularity_lowers_stage_hit": drop_recall_hit is not None
        and normal_recall_hit is not None
        and drop_recall_hit < normal_recall_hit
        and popularity_only["new_item_exposure"] == 0
        and kill_new_items["new_item_exposure"] == 0
        and kill_new_items["stage_hit_rate"]["recall"] == normal_recall_hit,
        "bandit_ok": run_bandit("eps_greedy")["rounds"] > 0,
    }
    status = "pass" if all(checks.values()) else "fail"
    payload = {
        "status": status,
        "checks": checks,
        "note": "合成演示/测试夹具，不是数据集；不用于业务读数/不进入案例圣经",
    }
    if args.out:
        _write_json(payload, args.out)
    else:
        _print_json(payload)
    return 0 if status == "pass" else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="B3 推荐系统全链路最小演示（合成数据，不是数据集）")
    sub = parser.add_subparsers(dest="command", required=True)

    chain_p = sub.add_parser("chain", help="四阶段最小链路（多路召回→粗排→精排→重排）")
    chain_p.add_argument("--model", choices=["lr", "fm"], default="lr")
    chain_p.add_argument(
        "--fault",
        choices=["drop_popularity", "popularity_only", "kill_new_items"],
        default=None,
    )
    chain_p.add_argument("--out", default=None)
    chain_p.set_defaults(func=cmd_chain)

    models_p = sub.add_parser("models", help="LR 与 FM 在同一合成 CTR 夹具上的对照")
    models_p.add_argument("--out", default=str(DEFAULT_OUT / "models.json"))
    models_p.set_defaults(func=cmd_models)

    bandit_p = sub.add_parser("bandit", help="ε-greedy 与 Thompson sampling 合成 toy")
    bandit_p.add_argument("--out", default=str(DEFAULT_OUT / "bandit.json"))
    bandit_p.set_defaults(func=cmd_bandit)

    check_p = sub.add_parser("check", help="自检：可复现、ID 前缀、切分、链路与 bandit 可运行")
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
