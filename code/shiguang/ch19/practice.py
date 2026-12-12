"""练习起点：把 TODO 换成你的实现，再去掉 test_practice.py 的 skip。"""

from __future__ import annotations

import numpy as np


def mean_and_outliers(prices: np.ndarray, threshold: float) -> tuple[float, int]:
    """TODO：返回均价和大于 threshold 的个数；空数组抛 ValueError。"""
    raise NotImplementedError


def normalize_rows(matrix: np.ndarray) -> np.ndarray:
    """TODO：每个品类减去自己的均价，返回同形状数组。"""
    raise NotImplementedError


def crop(image: np.ndarray, top: int, left: int, height: int, width: int) -> np.ndarray:
    """TODO：按像素坐标裁剪，越界抛 ValueError。"""
    raise NotImplementedError


def to_grayscale(image: np.ndarray) -> np.ndarray:
    """TODO：把 (H,W,3) 的 uint8 RGB 图转成 (H,W) 的 uint8 灰度图。"""
    raise NotImplementedError
