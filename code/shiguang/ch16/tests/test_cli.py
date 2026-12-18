"""第 16 章：CLI 入口测试，断言报告走 stdout 且默认三行不变。"""

import os
import subprocess
import sys
from pathlib import Path

import pytest

from settings import category, max_price

PROJECT_DIR = Path(__file__).parents[1]


def clean_env() -> dict[str, str]:
    """把默认价格、品类和导出变量钉成空，避免本机环境或 .env 影响。"""
    env = {
        **os.environ,
        "SHIGUANG_MAX_PRICE": "200",
        "SHIGUANG_CATEGORY": "",
        "SHIGUANG_EXPORT": "",
        "SHIGUANG_EXPORT_PATH": "",
    }
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def run_cli(env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "main.py"],
        cwd=PROJECT_DIR,
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env if env is not None else clean_env(),
        check=False,
    )


def test_cli_reports_200_limit() -> None:
    result = run_cli()
    assert result.returncode == 0
    assert "读取 8 行，7 件有有效价格" in result.stdout
    assert "价格上限 200 元：5 件，均价 93.80 元" in result.stdout
    assert "跳过：SP007（面议）" in result.stdout
    assert "品类" not in result.stdout


def test_cli_respects_env_limit() -> None:
    result = run_cli({**clean_env(), "SHIGUANG_MAX_PRICE": "300"})
    assert result.returncode == 0
    assert "价格上限 300 元：6 件，均价 128.17 元" in result.stdout
    assert "品类" not in result.stdout


def test_default_max_price(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("SHIGUANG_MAX_PRICE", raising=False)
    assert max_price() == 200


def test_default_category(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("SHIGUANG_CATEGORY", raising=False)
    assert category() == ""


def test_category_strips(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SHIGUANG_CATEGORY", "  数码  ")
    assert category() == "数码"
