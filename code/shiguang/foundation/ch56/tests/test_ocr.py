"""Tests for the rule-based text reader."""

from __future__ import annotations

import matplotlib.image as mpimg
import numpy as np

from data import _draw_text_plate
from ocr_route import read_text


def test_reads_clean_text(tmp_path) -> None:
    image = np.full((96, 96, 3), 245, dtype=np.uint8)
    _draw_text_plate(image, "M42")
    path = tmp_path / "clean.png"
    mpimg.imsave(path, image)
    assert read_text(path) == "M42"


def test_reads_other_text(tmp_path) -> None:
    image = np.full((96, 96, 3), 245, dtype=np.uint8)
    _draw_text_plate(image, "305")
    path = tmp_path / "clean305.png"
    mpimg.imsave(path, image)
    assert read_text(path) == "305"
