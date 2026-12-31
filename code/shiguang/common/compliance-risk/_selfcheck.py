"""compliance-risk 标准库自检脚本（不依赖 pytest/ruff 也可运行基本检查）。

只做快速冒烟：导入、模块名与标准库不冲突、夹具声明、六个子命令退出码。
完整测试见 tests/test_compliance_risk.py（pytest）。
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
FIXTURES = BASE / "fixtures"


def main() -> int:
    problems: list[str] = []
    stdlib = set(sys.stdlib_module_names)
    for path in BASE.glob("*.py"):
        stem = path.stem
        if stem in stdlib and stem not in {"main", "common"}:
            problems.append(f"模块名与标准库冲突：{path.name}")
    for path in sorted(FIXTURES.glob("fixture_*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if data.get("_notice") != "测试夹具，不是数据集；不用于业务读数/不进入案例圣经":
            problems.append(f"{path.name} 缺少 _notice 夹具声明")
    commands = [
        ["license", "--ledger", "fixtures/fixture_license_ok.json", "0"],
        ["license", "--ledger", "fixtures/fixture_license_bad.json", "1"],
        ["label", "--ledger", "fixtures/fixture_label_ok.json", "0"],
        ["label", "--ledger", "fixtures/fixture_label_bad.json", "1"],
        [
            "safety",
            "--cases",
            "fixtures/fixture_content_safety_ok.json",
            "--taxonomy",
            "fixtures/fixture_content_taxonomy.json",
            "0",
        ],
        [
            "safety",
            "--cases",
            "fixtures/fixture_content_safety_bad.json",
            "--taxonomy",
            "fixtures/fixture_content_taxonomy.json",
            "1",
        ],
        ["risk", "--assessment", "fixtures/fixture_risk_ok.json", "0"],
        ["risk", "--assessment", "fixtures/fixture_risk_bad.json", "1"],
        ["incident", "--report", "fixtures/fixture_incident_ok.json", "0"],
        ["incident", "--report", "fixtures/fixture_incident_bad.json", "1"],
        ["review", "--ledger", "fixtures/fixture_review_ok.json", "1"],
        ["review", "--ledger", "fixtures/fixture_review_bad.json", "1"],
    ]
    for command in commands:
        expected = int(command[-1])
        proc = subprocess.run(
            [sys.executable, str(BASE / "main.py"), *command[:-1]],
            cwd=str(BASE),
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        if proc.returncode != expected:
            problems.append(f"{command[:-1]} 退出码 {proc.returncode} != 期望 {expected}")
    if problems:
        for problem in problems:
            print(f"[FAIL] {problem}")
        return 1
    print("ok: selfcheck passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
