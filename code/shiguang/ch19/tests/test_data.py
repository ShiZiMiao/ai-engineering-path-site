from __future__ import annotations

import numpy as np
import pytest

from data import load_product_prices, make_prices, parse_price_text


def test_load_product_prices_skips_face_to_face() -> None:
    assert load_product_prices() == [300.0, 80.0, 450.0, 25.0, 45.0, 120.0, 199.0]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("300元", 300.0),
        ("1,299元", 1299.0),
        (" 45 元 ", 45.0),
        ("面议", None),
        ("", None),
        ("不是价格", None),
        ("-10元", None),
    ],
)
def test_parse_price_text(text: str, expected: float | None) -> None:
    assert parse_price_text(text) == expected


def test_make_prices_shape_range_and_dtype() -> None:
    prices = make_prices(n=1000, seed=42)
    assert prices.shape == (1000,)
    assert prices.dtype == np.float64
    assert prices.min() >= 1.0
    assert prices.max() <= 5000.0


def test_make_prices_is_reproducible_with_same_seed() -> None:
    np.testing.assert_array_equal(make_prices(n=20, seed=42), make_prices(n=20, seed=42))
