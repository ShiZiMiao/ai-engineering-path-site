"""A8 React + TypeScript（主）：离线组件与类型副本检查 CLI。

用法：
  python main.py check

说明：
- 运行时只用 Python 3.12 标准库；不安装 Node/React 工具链、不联网；
- check_components.py 是文本级离线检查，不是 TypeScript/JSX 编译器、不是 ESLint；
- 可选的 `npm install` / `npx tsc --noEmit` 需联网且不是验收前提，是否实跑见 RUNS.md。
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from check_components import BASE_DIR, main_checks_text, run_checks


def cmd_check(args: argparse.Namespace) -> int:
    base_dir = Path(args.base_dir)
    reference_dir = Path(args.reference_dir) if args.reference_dir else None
    results = run_checks(base_dir, reference_dir)
    failed = 0
    for name, ok, detail in results:
        mark = "PASS" if ok else "FAIL"
        suffix = f"（{detail}）" if detail else ""
        print(f"[{mark}] {name}{suffix}")
        if not ok:
            failed += 1
    print(f"check 汇总：{len(results) - failed}/{len(results)} 通过")
    print(main_checks_text())
    return 0 if failed == 0 else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="A8 React + TypeScript：离线检查（教学）")
    sub = parser.add_subparsers(dest="command", required=True)
    check_parser = sub.add_parser("check", help="离线检查组件、类型副本与夹具（不是 tsc）")
    check_parser.add_argument("--base-dir", default=str(BASE_DIR))
    check_parser.add_argument("--reference-dir", default=None)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "check":
        return cmd_check(args)
    return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
