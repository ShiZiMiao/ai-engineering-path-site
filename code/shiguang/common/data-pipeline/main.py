"""数据管道公共源 CLI：clean-dedup-split / check / kappa / tests。

默认参数指向 fixtures/ 里的**测试夹具，不是数据集；不用于业务读数/不进入案例圣经**。
退出码：0 通过；1 数据测试有 fail 或子命令失败；2 参数/输入错误。
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Any

from checks import has_failure, run_checks
from kappa import cohen_kappa
from pipeline import load_contract, read_rows, run_pipeline, write_rows

BASE = Path(__file__).resolve().parent
DEFAULT_INPUT = BASE / "fixtures" / "fixture_events_pipeline.csv"
DEFAULT_CONTRACT = BASE / "fixtures" / "contract.json"
DEFAULT_KAPPA = BASE / "fixtures" / "fixture_double_label.csv"
DEFAULT_OUT = BASE / "runs" / "fixture-output"


def _write_json(data: dict[str, Any], path: str | Path) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def cmd_clean_dedup_split(args: argparse.Namespace) -> int:
    rows, fields = read_rows(args.input)
    contract = load_contract(args.contract)
    out, ledger, extra = run_pipeline(rows, contract)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    all_fields = list(fields) + [c for c in extra if c not in fields]
    for name in ("train", "val", "test"):
        part = [r for r in out if r.get(contract.get("split_col") or "split") == name]
        write_rows(part, all_fields, out_dir / f"{name}.csv")
    write_rows(out, all_fields, out_dir / "all_clean.csv")
    _write_json(ledger, out_dir / "ledger.json")
    print(f"ledger: {json.dumps(ledger, ensure_ascii=False)}")
    print(f"out_dir: {out_dir}")
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    input_path = Path(args.input)
    contract = load_contract(args.contract)
    if input_path.is_dir():
        # 对 clean-dedup-split 的输出目录检查合并后的 all_clean.csv
        input_path = input_path / "all_clean.csv"
    if not input_path.exists() and Path(args.input) == DEFAULT_OUT:
        # 默认目录尚未生成时，直接对默认夹具在内存里跑一遍管道再检查
        rows, _ = read_rows(DEFAULT_INPUT)
        rows, _, _ = run_pipeline(rows, contract)
    else:
        rows, _ = read_rows(input_path)
    report = run_checks(rows, contract)
    if args.out:
        _write_json(report, args.out)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if has_failure(report) else 0


def cmd_kappa(args: argparse.Namespace) -> int:
    with Path(args.pairs).open(encoding="utf-8", newline="") as f:
        lines = [line for line in f if line.strip() and not line.lstrip().startswith("#")]
    reader = csv.DictReader(lines)
    rows = list(reader)
    a = [r["rater1"].strip() for r in rows]
    b = [r["rater2"].strip() for r in rows]
    result = cohen_kappa(a, b)
    report = {"pairs": str(args.pairs), **result}
    if args.out:
        _write_json(report, args.out)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def cmd_tests(args: argparse.Namespace) -> int:
    """不依赖 pytest 的最小自检：夹具跑管道→检查→kappa，确认默认链路可用。"""
    rows, _ = read_rows(DEFAULT_INPUT)
    contract = load_contract(DEFAULT_CONTRACT)
    out, ledger, _ = run_pipeline(rows, contract)
    report = run_checks(out, contract)
    with Path(DEFAULT_KAPPA).open(encoding="utf-8", newline="") as f:
        lines = [line for line in f if line.strip() and not line.lstrip().startswith("#")]
    krows = list(csv.DictReader(lines))
    k = cohen_kappa([r["rater1"].strip() for r in krows], [r["rater2"].strip() for r in krows])
    summary = {
        "ledger": ledger,
        "check": {name: report[name]["status"] for name in ("schema", "distribution", "leakage")},
        "kappa": {key: k[key] for key in ("n", "raw_agreement", "p_e", "kappa")},
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    ok = not has_failure(report) and all(v != "fail" for v in summary["check"].values())
    return 0 if ok else 1


def _add_split_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--input", default=str(DEFAULT_INPUT))
    parser.add_argument("--contract", default=str(DEFAULT_CONTRACT))
    parser.add_argument("--out-dir", default=str(DEFAULT_OUT))
    parser.set_defaults(func=cmd_clean_dedup_split)


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description="数据管道公共源最小 CLI（夹具仅用于测试）")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p1 = sub.add_parser("clean-dedup-split", help="清洗→去重→切分，写出各 split 与计数台账")
    _add_split_args(p1)
    p1b = sub.add_parser("data", help="同 clean-dedup-split（数据子命令别名）")
    _add_split_args(p1b)

    p2 = sub.add_parser("check", help="跑 schema/分布/泄漏三类数据测试")
    p2.add_argument("--input", default=str(DEFAULT_OUT))
    p2.add_argument("--contract", default=str(DEFAULT_CONTRACT))
    p2.add_argument("--out")
    p2.set_defaults(func=cmd_check)

    p3 = sub.add_parser("kappa", help="计算 raw agreement 与 Cohen's kappa")
    p3.add_argument("--pairs", default=str(DEFAULT_KAPPA))
    p3.add_argument("--out")
    p3.set_defaults(func=cmd_kappa)

    p4 = sub.add_parser("tests", help="不依赖 pytest 的夹具自检")
    p4.set_defaults(func=cmd_tests)
    return ap


def main(argv: list[str] | None = None) -> int:
    ap = build_parser()
    try:
        args = ap.parse_args(argv)
        return int(args.func(args))
    except (ValueError, KeyError, FileNotFoundError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
