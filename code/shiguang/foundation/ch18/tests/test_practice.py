from pathlib import Path

import pytest

import practice
from models import Product

pytestmark = pytest.mark.skip(reason="练习起点：补全 practice.py 后去掉本行")


def test_parse_raw() -> None:
    data = {
        "item_id": "SP001",
        "title": "键盘",
        "price": "300元",
        "condition": "九成新",
        "category": "数码",
    }
    row = practice.parse_raw(data)
    assert row["item_id"] == "SP001"


def test_json_source(tmp_path: Path) -> None:
    path = tmp_path / "rows.json"
    path.write_text("[]", encoding="utf-8")
    assert list(practice.JsonSource(path).rows()) == []


def test_group_by_category() -> None:
    product = Product("SP001", "键盘", "300元", "九成新", "数码")
    groups = practice.group_by_category([product])
    assert "数码" in groups
