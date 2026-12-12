"""第 16 章：带重试与计时的 CSV 导出。"""

from collections.abc import Sequence
from pathlib import Path

from patterns import csv_writer, retry, timed
from report import FIELDS, Row


@timed
@retry(times=3, delay=0.05, exceptions=(OSError,))
def export_rows(rows: Sequence[Row], path: Path) -> int:
    """把 rows 写成 UTF-8 CSV，返回写出条数；只写 FIELDS 五个字段。"""
    with csv_writer(path, FIELDS) as writer:
        writer.writerows(rows)
    return len(rows)
