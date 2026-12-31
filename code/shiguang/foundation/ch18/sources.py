"""第 18 章：行数据源；用 Protocol 描述“能提供 RawRow”的行为。"""

import csv
from collections.abc import Iterable, Iterator, Mapping
from pathlib import Path
from typing import Protocol, cast

from models import RawRow

REQUIRED_FIELDS = ("item_id", "title", "price", "condition", "category")


class RowSource(Protocol):
    """能逐行给出 RawRow 的数据源；不要求继承。"""

    def rows(self) -> Iterable[RawRow]: ...


class CsvSource:
    """从 CSV 文件读原始行；字段缺失或为空时抛 ValueError。"""

    def __init__(self, path: Path) -> None:
        self.path = path

    def rows(self) -> Iterator[RawRow]:
        with self.path.open(encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            for row in reader:
                normalized: dict[str, str | None] = {}
                for key, value in row.items():
                    if key is not None:
                        normalized[key] = value
                yield to_raw_row(normalized)


class ListSource:
    """把内存里的行当成数据源；测试和演示用。"""

    def __init__(self, rows: list[RawRow]) -> None:
        self._rows = rows

    def rows(self) -> Iterator[RawRow]:
        yield from self._rows


def to_raw_row(row: Mapping[str, str | None]) -> RawRow:
    """在边界校验 CSV 行；不假设 DictReader 已经给出正确形状。"""
    values: dict[str, str] = {}
    for key in REQUIRED_FIELDS:
        value = row.get(key)
        if value is None or value == "":
            raise ValueError(f"缺少字段或值为空：{key}")
        values[key] = value
    return cast(RawRow, values)
