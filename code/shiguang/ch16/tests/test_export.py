"""第 16 章：导出功能的 CLI 测试。"""

import os
import subprocess
import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).parents[1]


def clean_env() -> dict[str, str]:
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


def read_export(path: Path) -> list[str]:
    return path.read_text(encoding="utf-8").splitlines()


def test_export_default_off(tmp_path: Path) -> None:
    target = tmp_path / "export.csv"
    result = run_cli({**clean_env(), "SHIGUANG_EXPORT_PATH": str(target)})
    assert result.returncode == 0
    assert not target.exists()


def test_export_invalid_value_stays_off(tmp_path: Path) -> None:
    target = tmp_path / "export.csv"
    result = run_cli(
        {
            **clean_env(),
            "SHIGUANG_EXPORT": "maybe",
            "SHIGUANG_EXPORT_PATH": str(target),
        }
    )
    assert result.returncode == 0
    assert not target.exists()


def test_export_writes_filtered_rows(tmp_path: Path) -> None:
    target = tmp_path / "export.csv"
    result = run_cli(
        {
            **clean_env(),
            "SHIGUANG_EXPORT": "1",
            "SHIGUANG_EXPORT_PATH": str(target),
        }
    )
    assert result.returncode == 0
    lines = read_export(target)
    assert lines[0] == "item_id,title,price,condition,category"
    assert len(lines) == 6  # 表头 + 5 件
    text = "\n".join(lines)
    assert "SP007" not in text
    assert "SP008" in text


def test_export_category_subset(tmp_path: Path) -> None:
    target = tmp_path / "export.csv"
    result = run_cli(
        {
            **clean_env(),
            "SHIGUANG_CATEGORY": "数码",
            "SHIGUANG_EXPORT": "1",
            "SHIGUANG_EXPORT_PATH": str(target),
        }
    )
    assert result.returncode == 0
    lines = read_export(target)
    assert len(lines) == 2  # 表头 + SP008
    assert "SP008" in lines[1]


def test_export_empty_category_has_header_only(tmp_path: Path) -> None:
    target = tmp_path / "export.csv"
    result = run_cli(
        {
            **clean_env(),
            "SHIGUANG_CATEGORY": "家电",
            "SHIGUANG_EXPORT": "1",
            "SHIGUANG_EXPORT_PATH": str(target),
        }
    )
    assert result.returncode == 0
    assert read_export(target) == ["item_id,title,price,condition,category"]


def test_export_creates_parent_directory(tmp_path: Path) -> None:
    target = tmp_path / "out" / "export.csv"
    result = run_cli(
        {
            **clean_env(),
            "SHIGUANG_EXPORT": "1",
            "SHIGUANG_EXPORT_PATH": str(target),
        }
    )
    assert result.returncode == 0
    assert target.exists()
