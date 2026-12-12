"""图像数组操作：裁剪、翻转、亮度、灰度、通道均值、缩小。"""

from __future__ import annotations

import numpy as np


def crop(image: np.ndarray, top: int, left: int, height: int, width: int) -> np.ndarray:
    """按像素坐标裁剪；返回的是原数组的视图。"""
    if top < 0 or left < 0 or height <= 0 or width <= 0:
        raise ValueError("裁剪参数必须为非负坐标和正尺寸")
    if top + height > image.shape[0] or left + width > image.shape[1]:
        raise ValueError("裁剪区域超出图像边界")
    return image[top : top + height, left : left + width]


def flip_horizontal(image: np.ndarray) -> np.ndarray:
    """水平翻转：左右镜像。"""
    return image[:, ::-1]


def adjust_brightness(image: np.ndarray, delta: int) -> np.ndarray:
    """整体加亮/变暗；先转 int16 再 clip，避免 uint8 溢出。"""
    if image.dtype != np.uint8:
        raise ValueError("image 必须是 uint8")
    shifted = image.astype(np.int16) + delta
    return np.clip(shifted, 0, 255).astype(np.uint8)


def to_grayscale(image: np.ndarray) -> np.ndarray:
    """按 RGB 三通道加权和转灰度，形状从 (H,W,3) 变成 (H,W)。"""
    if image.ndim != 3 or image.shape[2] != 3:
        raise ValueError("image 必须是 (H,W,3) 的 RGB 数组")
    weights = np.array([0.299, 0.587, 0.114], dtype=np.float64)
    gray = (image.astype(np.float64) * weights).sum(axis=2)
    return np.round(gray).astype(np.uint8)


def channel_means(image: np.ndarray) -> np.ndarray:
    """每个颜色通道的平均值，返回形状 (3,)。"""
    if image.ndim != 3 or image.shape[2] != 3:
        raise ValueError("image 必须是 (H,W,3) 的 RGB 数组")
    return image.mean(axis=(0, 1))


def downscale(image: np.ndarray, step: int = 4) -> np.ndarray:
    """按步长抽样缩小；只用于演示，不做抗锯齿。"""
    if step < 1:
        raise ValueError("step 必须大于等于 1")
    return image[::step, ::step]
