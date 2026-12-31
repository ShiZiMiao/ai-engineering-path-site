"""构造示例：不是某个 AI 产品的真实输出。测试只覆盖默认 300 和数码。"""

import os
import subprocess
import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).parents[1]


def base_env() -> dict[str, str]:
    env = {
        **os.environ,
        "SHIGUANG_MAX_PRICE": "300",
        "SHIGUANG_CATEGORY": "",
    }
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def run_cli(env: dict[str, str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "main.py"],
        cwd=PROJECT_DIR,
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
        check=False,
    )


def test_cli_reports_300_limit() -> None:
    result = run_cli(base_env())
    assert result.returncode == 0
    assert "价格上限 300 元：6 件，均价 128.17 元" in result.stdout


def test_cli_category_300() -> None:
    result = run_cli({**base_env(), "SHIGUANG_CATEGORY": "数码"})
    assert result.returncode == 0
    assert "品类 数码：2 件，均价 249.50 元" in result.stdout
