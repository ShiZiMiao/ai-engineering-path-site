from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from data import make_image_array
from image_ops import (
    adjust_brightness,
    channel_means,
    crop,
    downscale,
    flip_horizontal,
    to_grayscale,
)
from make_image import load_image, save_png


@pytest.fixture
def rgb() -> np.ndarray:
    return np.array(
        [
            [[10, 20, 30], [40, 50, 60]],
            [[70, 80, 90], [100, 110, 120]],
        ],
        dtype=np.uint8,
    )


def test_grayscale_shape_and_values(rgb: np.ndarray) -> None:
    gray = to_grayscale(rgb)
    assert gray.shape == (2, 2)
    assert gray.dtype == np.uint8
    np.testing.assert_array_equal(gray, [[18, 48], [78, 108]])


def test_crop_and_bounds(rgb: np.ndarray) -> None:
    assert crop(rgb, 0, 0, 1, 1).shape == (1, 1, 3)
    with pytest.raises(ValueError):
        crop(rgb, 1, 1, 2, 2)


def test_flip_horizontal(rgb: np.ndarray) -> None:
    np.testing.assert_array_equal(flip_horizontal(rgb)[0, 0], [40, 50, 60])


def test_brightness_does_not_wrap() -> None:
    image = np.array([[[250, 10, 30]]], dtype=np.uint8)
    bright = adjust_brightness(image, delta=30)
    np.testing.assert_array_equal(bright, [[[255, 40, 60]]])


def test_channel_means(rgb: np.ndarray) -> None:
    np.testing.assert_allclose(channel_means(rgb), [55.0, 65.0, 75.0])


def test_downscale(rgb: np.ndarray) -> None:
    assert downscale(rgb, step=2).shape == (1, 1, 3)


def test_synthetic_image_shape() -> None:
    image = make_image_array()
    assert image.shape == (240, 320, 3)
    assert image.dtype == np.uint8


def test_png_round_trip(rgb: np.ndarray, tmp_path: Path) -> None:
    path = tmp_path / "rgb.png"
    save_png(rgb, path)
    loaded = load_image(path)
    assert loaded.shape == rgb.shape
    assert loaded.dtype == np.uint8
    np.testing.assert_array_equal(loaded, rgb)
