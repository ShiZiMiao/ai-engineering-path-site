"""A7 TypeScript 基础：离线类型样例检查 CLI。

用法：
  python main.py check

说明：
- 运行时只用 Python 3.12 标准库；不安装 Node/TypeScript 工具链、不联网；
- check_types.py 是文本/JSON 级离线检查，不是 TypeScript 编译器；
- 可选的 `npx tsc --noEmit` 需联网且不是验收前提，是否实跑见 RUNS.md。
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from check_types import BASE_DIR, main_checks_text, run_checks


def cmd_check(args: argparse.Namespace) -> int:
    base_dir = Path(args.base_dir)
    results = run_checks(base_dir)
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
    parser = argparse.ArgumentParser(description="A7 TypeScript 基础：离线类型样例检查（教学）")
    sub = parser.add_subparsers(dest="command", required=True)
    check_parser = sub.add_parser("check", help="离线检查类型样例与 A5 契约夹具（不是 tsc）")
    check_parser.add_argument("--base-dir", default=str(BASE_DIR))
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "check":
        return cmd_check(args)
    return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
