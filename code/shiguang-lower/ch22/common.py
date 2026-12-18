"""第 22 章审计器的共享工具：路径、读写与级别顺序。"""

from __future__ import annotations

import csv
import json
import logging
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ARCHIVE_DIR = ROOT / "archive"
RESULTS_DIR = ROOT / "results"
CONFIG_DIR = ROOT / "configs"
PROJECTS = ("p2", "p3", "diffusion")

# 结论强度：数值越大，离直接测量越近。
LEVELS = {"推测": 0, "估算": 1, "受控对比": 2, "实测": 3}


def setup_logging(verbose: bool = False) -> None:
    """命令行统一日志；测试里不依赖具体格式。"""
    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.INFO,
        format="%(levelname)s %(message)s",
    )


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict[str, object]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def ensure_dirs(*paths: Path) -> None:
    for path in paths:
        path.mkdir(parents=True, exist_ok=True)


def fmt(value: float, digits: int = 4) -> str:
    return f"{value:.{digits}f}"
