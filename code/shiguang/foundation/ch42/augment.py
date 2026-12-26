"""第 6 章数据增强：纯 tensor 的翻转/裁剪/亮度/对比度。

主线只用 torch，不依赖 torchvision/PIL；真实项目常用 torchvision.transforms
或 Albumentations，本章在工具层给链接。所有增强只在训练集调用，val/test
用 identity，避免把“随机变换后的读数”当成验证读数。
"""

from __future__ import annotations

import torch
import torch.nn.functional as F
from torch import Tensor

AUGMENTS = ("none", "basic", "strong")


def _uniform(generator: torch.Generator | None) -> float:
    """返回 [0,1) 的标量；显式 generator 让同 seed 可复现。"""
    return float(torch.rand((), generator=generator).item())


def random_flip(image: Tensor, p: float = 0.5, generator: torch.Generator | None = None) -> Tensor:
    """水平翻转 (3,H,W)；p=0.5 时约一半样本翻转。"""
    if not 0.0 <= p <= 1.0:
        raise ValueError("p 必须在 [0,1]")
    if _uniform(generator) < p:
        return torch.flip(image, dims=[-1])
    return image


def random_crop_translate(
    image: Tensor,
    max_shift: int = 3,
    generator: torch.Generator | None = None,
) -> Tensor:
    """先 replicate padding，再随机裁回原尺寸；模拟物体位置的小幅平移。"""
    if max_shift < 0:
        raise ValueError("max_shift 必须 >= 0")
    if max_shift == 0:
        return image
    if image.ndim != 3:
        raise ValueError("image 必须是 (C,H,W)")

    height, width = image.shape[-2:]
    pad = int(max_shift)
    padded = F.pad(image.unsqueeze(0), (pad, pad, pad, pad), mode="replicate").squeeze(0)
    top = int(torch.randint(0, 2 * pad + 1, (1,), generator=generator).item())
    left = int(torch.randint(0, 2 * pad + 1, (1,), generator=generator).item())
    return padded[:, top : top + height, left : left + width]


def random_brightness(
    image: Tensor,
    delta: float = 0.2,
    generator: torch.Generator | None = None,
) -> Tensor:
    """整体加一个 [-delta, delta] 的亮度偏移，再裁到 [0,1]。"""
    if not 0.0 <= delta <= 1.0:
        raise ValueError("delta 必须在 [0,1]")
    shift = (_uniform(generator) * 2.0 - 1.0) * delta
    return (image + shift).clamp(0.0, 1.0)


def random_contrast(
    image: Tensor,
    factor: float = 0.2,
    generator: torch.Generator | None = None,
) -> Tensor:
    """围绕图像均值缩放对比度；factor=0.2 表示 0.8–1.2 倍。"""
    if not 0.0 <= factor <= 1.0:
        raise ValueError("factor 必须在 [0,1]")
    scale = 1.0 + (_uniform(generator) * 2.0 - 1.0) * factor
    mean = image.mean(dim=(-2, -1), keepdim=True)
    return ((image - mean) * scale + mean).clamp(0.0, 1.0)


def apply_augment(
    image: Tensor,
    name: str,
    generator: torch.Generator | None = None,
) -> Tensor:
    """按名字应用增强；none 是恒等，basic/strong 的区别是强度与项数。"""
    if name == "none":
        return image
    if name == "basic":
        image = random_flip(image, 0.5, generator)
        image = random_crop_translate(image, 3, generator)
        return image
    if name == "strong":
        image = random_flip(image, 0.5, generator)
        image = random_crop_translate(image, 4, generator)
        image = random_brightness(image, 0.25, generator)
        image = random_contrast(image, 0.25, generator)
        return image
    raise ValueError(f"未知 augment: {name}")
