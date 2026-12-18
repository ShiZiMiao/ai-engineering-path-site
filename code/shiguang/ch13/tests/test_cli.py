"""第 13 章：CLI 入口测试，断言报告走 stdout。"""

import os
import subprocess
import sys
from pathlib import Path

import pytest

from settings import max_price

PROJECT_DIR = Path(__file__).parents[1]


def clean_env() -> dict[str, str]:
    """把默认价格钉成 200，避免本机 .env 影响；并让子进程用 UTF-8 输出。"""
    env = {**os.environ, "SHIGUANG_MAX_PRICE": "200"}
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def run_cli() -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "main.py"],
        cwd=PROJECT_DIR,
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=clean_env(),
        check=False,
    )


def test_cli_reports_200_limit() -> None:
    result = run_cli()
    assert result.returncode == 0
    assert "读取 8 行，7 件有有效价格" in result.stdout
    assert "价格上限 200 元：5 件，均价 93.80 元" in result.stdout


def test_cli_respects_env_limit() -> None:
    env = {**clean_env(), "SHIGUANG_MAX_PRICE": "300"}
    result = subprocess.run(
        [sys.executable, "main.py"],
        cwd=PROJECT_DIR,
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
        check=False,
    )
    assert result.returncode == 0
    assert "价格上限 300 元：6 件，均价 128.17 元" in result.stdout


def test_default_max_price(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("SHIGUANG_MAX_PRICE", raising=False)
    assert max_price() == 200
