"""第 15 章：把筛选结果写成 CSV。"""

import csv
from pathlib import Path

from report import FIELDS, Row


def export_rows(rows: list[Row], path: Path) -> int:
    """把 rows 写成 UTF-8 CSV，返回写出条数；只写 FIELDS 五个字段。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=FIELDS,
            extrasaction="ignore",
            lineterminator="\n",
        )
        writer.writeheader()
        writer.writerows(rows)
    return len(rows)
