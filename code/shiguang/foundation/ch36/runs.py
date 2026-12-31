"""最小实验追踪：只追加 JSONL，不引入外部工具。

字段与第 35 章 `EXPERIMENT_LOG.md` 的表头对齐；第 36 章把它并进
复现清单，`test` 记录额外带 freeze hash。
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from p1config import RUNS_PATH


def append_run(record: dict[str, object], path: Path = RUNS_PATH) -> dict[str, object]:
    payload = {
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        **record,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=False) + "\n")
    return payload


def read_runs(path: Path = RUNS_PATH) -> list[dict[str, object]]:
    if not path.exists():
        return []
    rows: list[dict[str, object]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            rows.append(json.loads(line))
    return rows


def print_runs(path: Path = RUNS_PATH) -> None:
    rows = read_runs(path)
    if not rows:
        print("runs: 空；先运行 python main.py train")
        return
    print("timestamp            run_id          task  model          primary        conclusion")
    for row in rows:
        print(
            f"{str(row.get('timestamp', '')):<20} "
            f"{str(row.get('run_id', '')):<15} "
            f"{str(row.get('task', '')):<5} "
            f"{str(row.get('model', '')):<14} "
            f"{str(row.get('primary', '')):<14} "
            f"{str(row.get('conclusion', ''))}"
        )
