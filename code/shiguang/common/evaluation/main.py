"""evaluation 公共源 CLI：metrics / agreement / interval / calibration / gate / judge。

默认参数指向 fixtures/ 里的**测试夹具，不是数据集；不用于业务读数/不进入案例圣经**。
退出码：0 通过（含仅有 skip）；1 门禁或检查 fail；2 参数/输入/契约错误。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from agreement import dual_label_agreement
from calibration import calibration_report
from gate import gate_exit_code, load_metrics_report, regression_gate
from intervals import paired_interval
from judge_stub import judge_agreement
from metrics import (
    MetricError,
    classification_metrics,
    load_contract,
    preference_metrics,
    ranking_metrics,
    read_csv_rows,
    regression_metrics,
)

BASE = Path(__file__).resolve().parent
FIXTURES = BASE / "fixtures"
DEFAULT_CONTRACT = str(FIXTURES / "contract.json")
DEFAULT_CLASSIFICATION = str(FIXTURES / "fixture_classification.csv")
DEFAULT_REGRESSION = str(FIXTURES / "fixture_regression.csv")
DEFAULT_RANKING = str(FIXTURES / "fixture_ranking.csv")
DEFAULT_DUAL_LABELS = str(FIXTURES / "fixture_dual_labels.csv")
DEFAULT_PAIRED = str(FIXTURES / "fixture_predictions_v1_v2.csv")
DEFAULT_BASELINE = str(FIXTURES / "fixture_baseline.json")
DEFAULT_CANDIDATE = str(FIXTURES / "fixture_candidate.json")
DEFAULT_TASK_INPUTS = {
    "classification": DEFAULT_CLASSIFICATION,
    "regression": DEFAULT_REGRESSION,
    "ranking": DEFAULT_RANKING,
    "preference": DEFAULT_PAIRED,
}


def _write_json(data: dict[str, Any], path: str | Path) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _print_json(data: dict[str, Any]) -> None:
    print(json.dumps(data, ensure_ascii=False, indent=2))


def cmd_metrics(args: argparse.Namespace) -> int:
    rows, _ = read_csv_rows(args.input)
    contract = load_contract(args.contract)
    builders = {
        "classification": classification_metrics,
        "regression": regression_metrics,
        "ranking": ranking_metrics,
        "preference": preference_metrics,
    }
    builder = builders.get(args.task)
    if builder is None:
        raise MetricError(f"未知 --task {args.task!r}；可选：{', '.join(sorted(builders))}")
    report = builder(rows, contract)
    report["input"] = str(args.input)
    if args.out:
        _write_json(report, args.out)
    _print_json(report)
    return 0


def cmd_agreement(args: argparse.Namespace) -> int:
    rows, _ = read_csv_rows(args.input)
    contract = load_contract(args.contract)
    report = dual_label_agreement(rows, contract)
    report["input"] = str(args.input)
    if args.out:
        _write_json(report, args.out)
    _print_json(report)
    return 1 if report.get("status") == "fail" else 0


def cmd_interval(args: argparse.Namespace) -> int:
    rows, _ = read_csv_rows(args.input)
    contract = load_contract(args.contract)
    report = paired_interval(rows, contract)
    report["input"] = str(args.input)
    if args.out:
        _write_json(report, args.out)
    _print_json(report)
    return 0


def cmd_calibration(args: argparse.Namespace) -> int:
    rows, _ = read_csv_rows(args.input)
    contract = load_contract(args.contract)
    report = calibration_report(rows, contract)
    report["input"] = str(args.input)
    if args.out:
        _write_json(report, args.out)
    _print_json(report)
    return 0


def cmd_gate(args: argparse.Namespace) -> int:
    contract = load_contract(args.contract)
    baseline = load_metrics_report(args.baseline, "baseline")
    candidate = load_metrics_report(args.candidate, "candidate")
    report = regression_gate(baseline, candidate, contract)
    report["baseline_path"] = str(args.baseline)
    report["candidate_path"] = str(args.candidate)
    if args.out:
        _write_json(report, args.out)
    _print_json(report)
    return gate_exit_code(report["status"])


def cmd_judge(args: argparse.Namespace) -> int:
    rows, _ = read_csv_rows(args.input)
    contract = load_contract(args.contract)
    report = judge_agreement(rows, contract)
    report["input"] = str(args.input)
    if args.out:
        _write_json(report, args.out)
    _print_json(report)
    return 0


def _add_io(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--contract", default=DEFAULT_CONTRACT, help="契约路径（默认 fixtures/contract.json）")
    parser.add_argument("--out", default=None, help="可选：把结果 JSON 写到该路径")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="evaluation 公共源 CLI（测试夹具，不是数据集）")
    sub = parser.add_subparsers(dest="command", required=True)

    metrics_p = sub.add_parser("metrics", help="分类/回归/排序/偏好指标")
    metrics_p.add_argument("--task", required=True, choices=["classification", "regression", "ranking", "preference"])
    metrics_p.add_argument("--input", default=None, help="默认按 --task 选对应夹具")
    _add_io(metrics_p)
    metrics_p.set_defaults(func=cmd_metrics)

    agreement_p = sub.add_parser("agreement", help="双标 raw agreement / Cohen's kappa")
    agreement_p.add_argument("--input", default=DEFAULT_DUAL_LABELS)
    _add_io(agreement_p)
    agreement_p.set_defaults(func=cmd_agreement)

    interval_p = sub.add_parser("interval", help="Wilson 区间与配对差值 bootstrap 区间")
    interval_p.add_argument("--input", default=DEFAULT_PAIRED)
    _add_io(interval_p)
    interval_p.set_defaults(func=cmd_interval)

    calibration_p = sub.add_parser("calibration", help="可靠性分箱与 ECE/Brier")
    calibration_p.add_argument("--input", default=DEFAULT_CLASSIFICATION)
    _add_io(calibration_p)
    calibration_p.set_defaults(func=cmd_calibration)

    gate_p = sub.add_parser("gate", help="模型能力回归门禁（退化非零退出）")
    gate_p.add_argument("--baseline", default=DEFAULT_BASELINE)
    gate_p.add_argument("--candidate", default=DEFAULT_CANDIDATE)
    _add_io(gate_p)
    gate_p.set_defaults(func=cmd_gate)

    judge_p = sub.add_parser("judge", help="构造桩 judge 一致性演示（不是真实 LLM）")
    judge_p.add_argument("--input", default=DEFAULT_PAIRED)
    _add_io(judge_p)
    judge_p.set_defaults(func=cmd_judge)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "metrics" and args.input is None:
        args.input = DEFAULT_TASK_INPUTS[args.task]
    try:
        return int(args.func(args))
    except MetricError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
