"""monitoring-mlops 公共源 CLI：trace / metrics / alerts / drift / gate / incident。

默认只把 --contract 指向 fixtures/contract.json；输入日志/指标/规则/漂移/门禁/事故夹具必须由命令显式给出。
fixtures/ 里全部是**测试夹具，不是数据集；不用于业务读数/不作为案例数据引用**；
SLO、阈值、窗口、分桶为示例参数，不是 SLO 承诺、不是实测、不是平台事故/读数。
退出码：0 仅 status="ok"（全通过）；1 任一 fail，或 status 为 ok_with_skip / skip（跳过不算通过）；
2 参数/输入/契约错误。不联网、不调用任何 APM/日志/追踪/告警/MLOps 平台、不使用 GPU、不需要 API key。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from alerts import run_alerts
from common import CheckError, exit_code_for, load_contract
from drift import run_drift
from incident_review import run_incident
from metrics import run_metrics
from mlops_gate import run_gate
from trace_logs import run_trace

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


def cmd_trace(args: argparse.Namespace) -> int:
    contract = load_contract(args.contract)
    result = run_trace(args.logs, contract)
    return _finish(result, args.out)


def cmd_metrics(args: argparse.Namespace) -> int:
    contract = load_contract(args.contract)
    result = run_metrics(args.input, contract, args.params)
    return _finish(result, args.out)


def cmd_alerts(args: argparse.Namespace) -> int:
    contract = load_contract(args.contract)
    result = run_alerts(args.rules, args.observations, contract)
    return _finish(result, args.out)


def cmd_drift(args: argparse.Namespace) -> int:
    contract = load_contract(args.contract)
    result = run_drift(args.baseline, args.current, contract, args.params, args.labels)
    return _finish(result, args.out)


def cmd_gate(args: argparse.Namespace) -> int:
    contract = load_contract(args.contract)
    result = run_gate(args.bundle, contract)
    return _finish(result, args.out)


def cmd_incident(args: argparse.Namespace) -> int:
    contract = load_contract(args.contract)
    result = run_incident(args.incident, contract)
    return _finish(result, args.out)


def _add_common(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--contract", default=DEFAULT_CONTRACT, help="契约路径（默认 fixtures/contract.json）")
    parser.add_argument("--out", default=None, help="可选：把结果 JSON 写到该路径")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="monitoring-mlops 公共源 CLI（测试夹具，不是数据集）")
    sub = parser.add_subparsers(dest="command", required=True)

    tr = sub.add_parser("trace", help="结构化日志校验、Trace/Span 树还原、耗时、Token 与工具调用、首错 Span")
    tr.add_argument("--logs", required=True, help="JSONL 日志夹具路径")
    _add_common(tr)
    tr.set_defaults(func=cmd_trace)

    me = sub.add_parser("metrics", help="指标按窗口聚合：计数、成功率、错误率、超时率、分位与窗口缺口")
    me.add_argument("--input", required=True, help="指标 CSV 夹具路径")
    me.add_argument("--params", default=None, help="可选：指标参数 JSON（窗口/分位/起点），缺省读 CSV 头 # params")
    _add_common(me)
    me.set_defaults(func=cmd_metrics)

    al = sub.add_parser("alerts", help="SLO 错误预算与告警规则状态（ok/pending/firing/resolved/skip）")
    al.add_argument("--rules", required=True, help="SLO 与告警规则夹具路径")
    al.add_argument("--observations", required=True, help="告警观测夹具路径")
    _add_common(al)
    al.set_defaults(func=cmd_alerts)

    dr = sub.add_parser("drift", help="数据漂移与质量：PSI、缺失率变化、未见过类别、分位变化、延迟标签")
    dr.add_argument("--baseline", required=True, help="基线特征表 CSV 路径")
    dr.add_argument("--current", required=True, help="当前特征表 CSV 路径")
    dr.add_argument("--params", default=None, help="可选：漂移参数 JSON，缺省读基线 CSV 头 # params")
    dr.add_argument("--labels", default=None, help="可选：延迟标签夹具 JSON")
    _add_common(dr)
    dr.set_defaults(func=cmd_drift)

    ga = sub.add_parser("gate", help="数据卡/模型卡/评测门/回归门/复现清单与版本关联校验")
    ga.add_argument("--bundle", required=True, help="MLOps 门禁夹具路径")
    _add_common(ga)
    ga.set_defaults(func=cmd_gate)

    inc = sub.add_parser("incident", help="事故记录校验：时间线、证据、根因、缓解/回滚、行动项")
    inc.add_argument("--incident", required=True, help="事故记录夹具路径")
    _add_common(inc)
    inc.set_defaults(func=cmd_incident)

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
