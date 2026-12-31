"""第 14 章：品类筛选的单元与 CLI 测试。"""

import os
import subprocess
import sys
from pathlib import Path

from report import filter_by_category

PROJECT_DIR = Path(__file__).parents[1]
Row = dict[str, str]


def sample_rows() -> list[Row]:
    return [
        {
            "item_id": "SP001",
            "title": "机械键盘",
            "price": "300元",
            "condition": "九成新",
            "category": "数码",
        },
        {
            "item_id": "SP002",
            "title": "家用厨具",
            "price": "80元",
            "condition": "九成新",
            "category": "生活用品",
        },
    ]


def test_filter_by_category_exact() -> None:
    picked = filter_by_category(sample_rows(), "数码")
    assert [row["item_id"] for row in picked] == ["SP001"]


def test_filter_by_category_empty_returns_all() -> None:
    rows = sample_rows()
    assert filter_by_category(rows, "") == rows


def test_filter_by_category_unknown_returns_empty() -> None:
    assert filter_by_category(sample_rows(), "家电") == []


def base_env() -> dict[str, str]:
    env = {
        **os.environ,
        "SHIGUANG_MAX_PRICE": "200",
        "SHIGUANG_CATEGORY": "",
        "SHIGUANG_EXPORT": "",
        "SHIGUANG_EXPORT_PATH": "",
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


def test_cli_category_keeps_price_line_and_adds_category_line() -> None:
    result = run_cli({**base_env(), "SHIGUANG_CATEGORY": "数码"})
    assert result.returncode == 0
    assert "价格上限 200 元：5 件，均价 93.80 元" in result.stdout
    assert "品类 数码：1 件，均价 199.00 元" in result.stdout


def test_cli_unknown_category_prints_zero_and_warns() -> None:
    result = run_cli({**base_env(), "SHIGUANG_CATEGORY": "家电"})
    assert result.returncode == 0
    assert "品类 家电：0 件，均价 0.00 元" in result.stdout
    assert "品类 家电 不在数据中" in result.stderr
