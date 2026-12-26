"""数据增强的软件测试：形状、值域、翻转可逆、generator 可复现。"""

from __future__ import annotations

import torch
from augment import (
    apply_augment,
    random_brightness,
    random_contrast,
    random_crop_translate,
    random_flip,
)


def _image() -> torch.Tensor:
    return torch.rand((3, 32, 32), dtype=torch.float32)


def test_flip_is_involution() -> None:
    image = _image()
    generator = torch.Generator().manual_seed(1)
    flipped = random_flip(image, p=1.0, generator=generator)
    back = random_flip(flipped, p=1.0, generator=generator)
    assert torch.equal(image, back)


def test_crop_keeps_shape_and_range() -> None:
    image = _image()
    cropped = random_crop_translate(image, max_shift=3, generator=torch.Generator().manual_seed(2))
    assert cropped.shape == image.shape
    assert float(cropped.min()) >= 0.0
    assert float(cropped.max()) <= 1.0


def test_brightness_and_contrast_keep_range() -> None:
    image = _image()
    bright = random_brightness(image, delta=0.5, generator=torch.Generator().manual_seed(3))
    contrast = random_contrast(image, factor=0.5, generator=torch.Generator().manual_seed(4))
    for output in (bright, contrast):
        assert output.shape == image.shape
        assert float(output.min()) >= 0.0
        assert float(output.max()) <= 1.0


def test_augment_levels_keep_shape() -> None:
    image = _image()
    for name in ("none", "basic", "strong"):
        output = apply_augment(image, name, torch.Generator().manual_seed(5))
        assert output.shape == image.shape
        assert float(output.min()) >= 0.0
        assert float(output.max()) <= 1.0


def test_generator_makes_augmentation_reproducible() -> None:
    image = _image()
    first = apply_augment(image, "strong", torch.Generator().manual_seed(99))
    second = apply_augment(image, "strong", torch.Generator().manual_seed(99))
    assert torch.equal(first, second)


def test_unknown_augment_raises() -> None:
    try:
        apply_augment(_image(), "bad", torch.Generator().manual_seed(0))
    except ValueError:
        return
    raise AssertionError("未知增强应抛出 ValueError")
