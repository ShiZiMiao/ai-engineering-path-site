from __future__ import annotations

import numpy as np
import pytest

import practice

SKIP = pytest.mark.skip(reason="练习起点：完成对应的 practice.py TODO 后去掉这一行")


@SKIP
def test_mean_and_outliers() -> None:
    prices = np.array([10.0, 20.0, 30.0, 40.0])
    assert practice.mean_and_outliers(prices, 25.0) == (25.0, 2)

    with pytest.raises(ValueError):
        practice.mean_and_outliers(np.array([], dtype=np.float64), 25.0)


@SKIP
def test_normalize_rows() -> None:
    matrix = np.array([[1, 2, 3], [4, 5, 6]])
    np.testing.assert_allclose(
        practice.normalize_rows(matrix),
        [[-1.0, 0.0, 1.0], [-1.0, 0.0, 1.0]],
    )


@SKIP
def test_crop() -> None:
    image = np.arange(3 * 4 * 3, dtype=np.uint8).reshape(3, 4, 3)
    assert practice.crop(image, 0, 0, 2, 2).shape == (2, 2, 3)

    with pytest.raises(ValueError):
        practice.crop(image, 2, 2, 2, 2)


@SKIP
def test_to_grayscale() -> None:
    image = np.array(
        [
            [[10, 20, 30], [40, 50, 60]],
            [[70, 80, 90], [100, 110, 120]],
        ],
        dtype=np.uint8,
    )
    gray = practice.to_grayscale(image)
    assert gray.shape == (2, 2)
    assert gray.dtype == np.uint8
    np.testing.assert_array_equal(gray, [[18, 48], [78, 108]])
