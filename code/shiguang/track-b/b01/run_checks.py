"""对 §6.12 只读派生视图跑公共数据测试；报告只记 pass/fail/skip 与原因。

派生视图，来源 §6.12，不改源；教学运行产物。
out/check.json 只记状态与原因，不写业务读数、不落盘派生数据行、不冒充源数据。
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

from view import load_view, to_rows  # noqa: E402

DEFAULT_CONTRACT = BASE / "contract.json"
DEFAULT_OUT = BASE / "out" / "check.json"


def load_contract(path: str | Path = DEFAULT_CONTRACT) -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def build_report(contract: dict[str, Any]) -> dict[str, Any]:
    rows = to_rows(load_view())
    report = run_checks(rows, contract)
    out: dict[str, Any] = {
        "source": "派生视图，来源 §6.12，不改源；教学运行产物",
        "contract": "code/shiguang/track-b/b01/contract.json",
    }
    for name in ("schema", "distribution", "leakage"):
        part = report[name]
        item: dict[str, Any] = {"status": part["status"], "reasons": part.get("reasons", [])}
        if part.get("skipped"):
            item["skipped"] = part["skipped"]
        out[name] = item
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="对 §6.12 只读派生视图跑数据测试（不落盘数据）")
    ap.add_argument("--contract", default=str(DEFAULT_CONTRACT))
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    args = ap.parse_args(argv)
    try:
        contract = load_contract(args.contract)
        report = build_report(contract)
    except (FileNotFoundError, ValueError, KeyError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if has_failure({**report}) else 0


if __name__ == "__main__":
    raise SystemExit(main())
