"""compliance-risk 公共源 CLI：license / label / safety / risk / incident / review。

默认只把 --contract 指向 fixtures/contract.json；输入夹具必须由命令显式给出。
fixtures/ 里全部是**测试夹具，不是数据集；不用于业务读数/不进入案例圣经**；
规则/评分/策略/复核周期为示例参数，不是法律要求、不是合规结论、不是真实组织读数。
退出码：0 仅 status="ok"（全通过）；1 任一 fail，或 status 为 ok_with_skip / skip（跳过不算通过）；
2 参数/输入/契约错误。不联网、不调用法务数据库/监管系统/内容审核服务/模型 API、不使用 GPU、不需要 API key。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from common import CheckError, exit_code_for, load_contract
from compliance_review import run_review
from content_label import run_label
from content_safety import run_safety
from incident_report import run_incident
from license_ledger import run_license
from risk_assess import run_risk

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


def cmd_license(args: argparse.Namespace) -> int:
    contract = load_contract(args.contract)
    return _finish(run_license(args.ledger, contract), args.out)


def cmd_label(args: argparse.Namespace) -> int:
    contract = load_contract(args.contract)
    return _finish(run_label(args.ledger, contract), args.out)


def cmd_safety(args: argparse.Namespace) -> int:
    contract = load_contract(args.contract)
    return _finish(run_safety(args.cases, args.taxonomy, contract), args.out)


def cmd_risk(args: argparse.Namespace) -> int:
    contract = load_contract(args.contract)
    return _finish(run_risk(args.assessment, contract), args.out)


def cmd_incident(args: argparse.Namespace) -> int:
    contract = load_contract(args.contract)
    return _finish(run_incident(args.report, contract), args.out)


def cmd_review(args: argparse.Namespace) -> int:
    contract = load_contract(args.contract)
    return _finish(run_review(args.ledger, contract), args.out)


def _add_common(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--contract", default=DEFAULT_CONTRACT, help="契约路径（默认 fixtures/contract.json）")
    parser.add_argument("--out", default=None, help="可选：把结果 JSON 写到该路径")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="compliance-risk 公共源 CLI（测试夹具，不是数据集）")
    sub = parser.add_subparsers(dest="command", required=True)

    li = sub.add_parser("license", help="许可与授权链台账校验：来源、许可状态、用途、义务、证据与结论")
    li.add_argument("--ledger", required=True, help="许可与授权链台账夹具路径")
    _add_common(li)
    li.set_defaults(func=cmd_license)

    la = sub.add_parser("label", help="生成合成内容标识/披露检查：可见标识、元数据、披露、记录与策略")
    la.add_argument("--ledger", required=True, help="生成合成内容标识与披露记录夹具路径")
    _add_common(la)
    la.set_defaults(func=cmd_label)

    sa = sub.add_parser("safety", help="内容安全分类清单检查：类别、严重度、决策、人工复核、原因与证据")
    sa.add_argument("--cases", required=True, help="内容安全案例清单夹具路径")
    sa.add_argument("--taxonomy", required=True, help="教学类别定义夹具路径（不是平台违禁清单）")
    _add_common(sa)
    sa.set_defaults(func=cmd_safety)

    ri = sub.add_parser("risk", help="风险评估：显式评分、风险等级、缓解、责任人、残余风险与复核日期")
    ri.add_argument("--assessment", required=True, help="风险评估夹具路径")
    _add_common(ri)
    ri.set_defaults(func=cmd_risk)

    inci = sub.add_parser("incident", help="合规事件记录校验：时间线、证据、报告决策、纠正措施与演练复盘")
    inci.add_argument("--report", required=True, help="合规事件记录夹具路径")
    _add_common(inci)
    inci.set_defaults(func=cmd_incident)

    re = sub.add_parser("review", help="合规运营复核台账：责任人、复核周期、逾期、例外、版本与第三人检查")
    re.add_argument("--ledger", required=True, help="合规运营复核台账夹具路径")
    _add_common(re)
    re.set_defaults(func=cmd_review)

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
