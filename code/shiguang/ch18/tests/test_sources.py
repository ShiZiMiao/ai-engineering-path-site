from pathlib import Path

import pytest

from models import RawRow
from sources import CsvSource, ListSource, RowSource, to_raw_row

DATA_PATH = Path(__file__).parents[1] / "products.csv"


def test_csv_and_list_source_agree() -> None:
    csv_rows = list(CsvSource(DATA_PATH).rows())
    list_rows = list(ListSource(csv_rows).rows())
    assert csv_rows == list_rows
    assert len(csv_rows) == 8


def test_to_raw_row_rejects_missing_field() -> None:
    with pytest.raises(ValueError):
        to_raw_row({"item_id": "SP001", "title": "键盘", "price": "300元"})


def test_list_source_satisfies_protocol() -> None:
    source: RowSource = ListSource([])
    assert list(source.rows()) == []


class FakeSource:
    def __init__(self, rows: list[RawRow]) -> None:
        self._rows = rows

    def rows(self) -> list[RawRow]:
        return self._rows


def test_fake_source_satisfies_protocol_without_inheritance() -> None:
    source: RowSource = FakeSource([])
    assert list(source.rows()) == []
