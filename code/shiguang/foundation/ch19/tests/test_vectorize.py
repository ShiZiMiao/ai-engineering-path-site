from __future__ import annotations

import numpy as np
import pytest

from baseline import mean_and_outliers_loop
from vectorize import apply_discount, clip_prices, mean_and_outliers, where_demo


def test_mean_and_outliers_agree_with_loop() -> None:
    prices = np.array([10.0, 20.0, 30.0, 40.0])
    assert mean_and_outliers(prices, 25.0) == (25.0, 2)
    assert mean_and_outliers_loop(prices.tolist(), 25.0) == (25.0, 2)


def test_empty_array_raises() -> None:
    with pytest.raises(ValueError):
        mean_and_outliers(np.array([], dtype=np.float64), 10.0)
    with pytest.raises(ValueError):
        mean_and_outliers_loop([], 10.0)


def test_apply_discount_returns_float_array() -> None:
    result = apply_discount(np.array([100, 200]), 0.1)
    assert result.dtype == np.float64
    np.testing.assert_allclose(result, [90.0, 180.0])


def test_apply_discount_rejects_bad_rate() -> None:
    with pytest.raises(ValueError):
        apply_discount(np.array([100]), 1.2)


def test_clip_prices() -> None:
    np.testing.assert_array_equal(clip_prices(np.array([0, 5, 20]), 1, 10), [1, 5, 10])


def test_where_demo() -> None:
    np.testing.assert_allclose(
        where_demo(np.array([10.0, 20.0, 30.0, 40.0]), 25.0),
        [10.0, 20.0, 24.0, 32.0],
    )
