"""inference-deploy 公共源 CLI：baseline / cost / capacity / config / degrade / select。

默认只把 --contract 指向 fixtures/contract.json；输入/参数/场景夹具都由命令显式给出。
fixtures/ 里全部是**测试夹具，不是数据集；不用于业务读数/不进入案例圣经**；
成本与容量参数是示例参数，不是报价、不是实测。
退出码：0 仅 status="ok"（全通过）；1 任一 fail，或 status 为 ok_with_skip / skip（跳过不算通过）；
2 参数/输入/契约错误。不联网、不调用推理引擎、不使用 GPU、不需要 API key。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from baseline import run_baseline
from capacity import run_capacity
from common import CheckError, exit_code_for, load_contract
from config_check import run_config
from cost import run_cost
from degrade import run_degrade
from selection import run_select

BASE = Path(__file__).resolve().parent
FIXTURES = BASE / "fixtures"
DEFAULT_CONTRACT = str(FIXTURES / "contract.json")


def _print_json(data: dict[str, Any]) -> None:
    print(json.dumps(data, ensure_ascii=False, indent=2))


def _finish(result: dict[str, Any], out: str | None) -> int:
    if out:
        p = Path(out)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    _print_json(result)
    return exit_code_for(result)


def cmd_baseline(args: argparse.Namespace) -> int:
    contract = load_contract(args.contract)
    result = run_baseline(args.input, contract)
    return _finish(result, args.out)


def cmd_cost(args: argparse.Namespace) -> int:
    contract = load_contract(args.contract)
    result = run_cost(args.params, contract)
    return _finish(result, args.out)


def cmd_capacity(args: argparse.Namespace) -> int:
    contract = load_contract(args.contract)
    result = run_capacity(args.scenario, contract)
    return _finish(result, args.out)


def cmd_config(args: argparse.Namespace) -> int:
    contract = load_contract(args.contract)
    result = run_config(args.config, contract)
    return _finish(result, args.out)


def cmd_degrade(args: argparse.Namespace) -> int:
    contract = load_contract(args.contract)
    result = run_degrade(args.thresholds, contract)
    return _finish(result, args.out)


def cmd_select(args: argparse.Namespace) -> int:
    contract = load_contract(args.contract)
    result = run_select(args.scenarios, contract)
    return _finish(result, args.out)


def _add_common(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--contract", default=DEFAULT_CONTRACT, help="契约路径（默认 fixtures/contract.json）")
    parser.add_argument("--out", default=None, help="可选：把结果 JSON 写到该路径")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="inference-deploy 公共源 CLI（测试夹具，不是数据集）")
    sub = parser.add_subparsers(dest="command", required=True)

    bl = sub.add_parser("baseline", help="性能基线：TTFT/TPOT/端到端 P50/P95、成功率与超时率")
    bl.add_argument("--input", required=True, help="基线 CSV 路径")
    _add_common(bl)
    bl.set_defaults(func=cmd_baseline)

    cost = sub.add_parser("cost", help="每百万 token 成本估算（示例参数，非报价）与利用率敏感性")
    cost.add_argument("--params", required=True, help="成本参数夹具路径")
    _add_common(cost)
    cost.set_defaults(func=cmd_cost)

    cap = sub.add_parser("capacity", help="容量与余量估算：实例数、余量、并发上限使用情况")
    cap.add_argument("--scenario", required=True, help="容量场景夹具路径")
    _add_common(cap)
    cap.set_defaults(func=cmd_capacity)

    cfg = sub.add_parser("config", help="部署配置契约校验（必需字段、范围、组合约束、密钥引用、健康/就绪）")
    cfg.add_argument("--config", required=True, help="部署配置夹具路径")
    _add_common(cfg)
    cfg.set_defaults(func=cmd_config)

    deg = sub.add_parser("degrade", help="降级阶梯决策：触发档位、恢复与回滚条件、质量门")
    deg.add_argument("--thresholds", required=True, help="降级阈值与观测夹具路径")
    _add_common(deg)
    deg.set_defaults(func=cmd_degrade)

    sel = sub.add_parser("select", help="部署形态与量化选型对照")
    sel.add_argument("--scenarios", required=True, help="选型场景夹具路径")
    _add_common(sel)
    sel.set_defaults(func=cmd_select)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except CheckError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
