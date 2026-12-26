"""对 A11 只读派生视图与构造日志夹具跑公共数据测试；报告只记 pass/fail/skip 与原因。

派生视图，来源 A10 构造用量日志，不改源；教学运行产物。
fixtures/fixture_request_log.csv 是构造示例/测试夹具，不是数据集。
out/*.json 只记状态与原因，不写业务读数、不落盘派生数据行、不冒充源数据。
退出码：0 无 fail；1 有 fail；2 输入/参数错误。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

BASE = Path(__file__).resolve().parent
COMMON = BASE.parents[1] / "common" / "data-pipeline"
if str(COMMON) not in sys.path:
    sys.path.insert(0, str(COMMON))

from checks import has_failure, run_checks  # noqa: E402
from pipeline import load_contract as load_common_contract  # noqa: E402
from pipeline import read_rows, run_pipeline  # noqa: E402
from view import SOURCE_NOTE, load_view, to_rows  # noqa: E402

DEFAULT_CONTRACT = BASE / "contract.json"
DEFAULT_OUT = BASE / "out" / "check.json"
FIXTURE_CSV = BASE / "fixtures" / "fixture_request_log.csv"
FIXTURE_CONTRACT = BASE / "fixtures" / "fixture_request_log_contract.json"
FIXTURE_OUT = BASE / "out" / "fixture_check.json"


def _load_json(path: str | Path) -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _compact(report: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for name in ("schema", "distribution", "leakage"):
        part = report[name]
        item: dict[str, Any] = {"status": part["status"], "reasons": part.get("reasons", [])}
        if part.get("skipped"):
            item["skipped"] = part["skipped"]
        out[name] = item
    return out


def build_view_report(contract: dict[str, Any] | None = None) -> dict[str, Any]:
    contract = contract if contract is not None else _load_json(DEFAULT_CONTRACT)
    report = run_checks(to_rows(load_view()), contract)
    return {
        "source": SOURCE_NOTE,
        "contract": "code/shiguang/track-a/a11/contract.json",
        **_compact(report),
    }


def build_fixture_report() -> dict[str, Any]:
    rows, _ = read_rows(FIXTURE_CSV)
    contract = load_common_contract(FIXTURE_CONTRACT)
    out, ledger, _ = run_pipeline(rows, contract)
    report = run_checks(out, contract)
    return {
        "source": "构造示例/测试夹具，不是数据集；不用于业务读数/不进入案例圣经",
        "contract": "code/shiguang/track-a/a11/fixtures/fixture_request_log_contract.json",
        "ledger": {
            "raw": ledger["raw"],
            "clean": ledger["clean"],
            "dedup_exact": ledger["dedup_exact"],
            "dedup_near": ledger["dedup_near"],
            "final": ledger["final"],
        },
        **_compact(report),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="A11 派生视图与构造夹具的数据测试（不落盘数据行）")
    ap.add_argument(
        "--fixture", action="store_true", help="对构造日志夹具跑清洗→去重→切分后的三类检查"
    )
    ap.add_argument("--contract", default=str(DEFAULT_CONTRACT))
    ap.add_argument("--out")
    args = ap.parse_args(argv)
    try:
        if args.fixture:
            report = build_fixture_report()
            out_path = Path(args.out) if args.out else FIXTURE_OUT
        else:
            report = build_view_report(_load_json(args.contract))
            out_path = Path(args.out) if args.out else DEFAULT_OUT
    except (FileNotFoundError, ValueError, KeyError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if has_failure(report) else 0


if __name__ == "__main__":
    raise SystemExit(main())
