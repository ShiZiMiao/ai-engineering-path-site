import pytest

from iterutils import first, index_by
from models import Product


def test_index_by_preserves_type() -> None:
    products = [Product("SP001", "键盘", "300元", "九成新", "数码")]
    indexed = index_by(products, key=lambda product: product.item_id)
    assert indexed["SP001"].title == "键盘"


def test_first_with_default() -> None:
    assert first([1, 2, 3]) == 1
    assert first([], "none") == "none"


def test_first_empty_raises() -> None:
    with pytest.raises(IndexError):
        first([])
