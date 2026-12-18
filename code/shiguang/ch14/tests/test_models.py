"""第 13 章：Pydantic 小例的合法/非法用例。"""

import pytest

pytest.importorskip("pydantic")

from pydantic import ValidationError  # noqa: E402, I001

from models import validate_row  # noqa: E402, I001


def test_product_valid() -> None:
    product = validate_row(
        {
            "item_id": "SP001",
            "title": "机械键盘",
            "price": 300,
            "condition": "九成新",
            "category": "数码",
        }
    )
    assert product.price == 300.0


@pytest.mark.parametrize(
    ("field", "row"),
    [
        (
            "price",
            {
                "item_id": "SP001",
                "title": "机械键盘",
                "price": -1,
                "condition": "九成新",
                "category": "数码",
            },
        ),
        (
            "title",
            {
                "item_id": "SP001",
                "price": 300,
                "condition": "九成新",
                "category": "数码",
            },
        ),
    ],
)
def test_product_invalid_reports_field(field: str, row: dict[str, object]) -> None:
    with pytest.raises(ValidationError) as exc_info:
        validate_row(row)
    assert exc_info.value.errors()[0]["loc"] == (field,)
