"""形状公式、手写卷积/max pooling、感受野的软件测试。"""

from __future__ import annotations

import torch
import torch.nn.functional as F
from ops import (
    conv_output_size,
    gap_receptive_field,
    manual_conv2d,
    manual_max_pool2d,
    receptive_field,
)


def test_conv_output_size_cases() -> None:
    assert conv_output_size(32, 3, padding=1, stride=1) == 32
    assert conv_output_size(32, 2, padding=0, stride=2) == 16
    assert conv_output_size(5, 3, padding=0, stride=1) == 3
    assert conv_output_size(7, 3, padding=0, stride=2) == 3


def test_manual_conv_matches_pytorch() -> None:
    torch.manual_seed(0)
    image = torch.rand((1, 5, 5))
    weight = torch.rand((1, 1, 3, 3))
    bias = torch.rand((1,))
    expected = F.conv2d(image.unsqueeze(0), weight, bias).squeeze(0)
    actual = manual_conv2d(image, weight, bias)
    assert torch.allclose(actual, expected, atol=1e-6)


def test_manual_conv_with_padding_and_stride() -> None:
    torch.manual_seed(1)
    image = torch.rand((2, 7, 7))
    weight = torch.rand((3, 2, 3, 3))
    expected = F.conv2d(image.unsqueeze(0), weight, padding=1, stride=2).squeeze(0)
    actual = manual_conv2d(image, weight, padding=1, stride=2)
    assert torch.allclose(actual, expected, atol=1e-6)


def test_manual_max_pool_matches_pytorch() -> None:
    torch.manual_seed(2)
    image = torch.rand((2, 8, 8))
    expected = F.max_pool2d(image.unsqueeze(0), kernel_size=2, stride=2).squeeze(0)
    actual = manual_max_pool2d(image, kernel=2, stride=2)
    assert torch.allclose(actual, expected)


def test_receptive_field_sequence() -> None:
    rfs = receptive_field([(3, 1), (2, 2), (3, 1), (2, 2), (3, 1)])
    assert rfs == [3, 4, 8, 10, 18]
    assert gap_receptive_field(rfs[-1], feature_size=8, jump=4) == 46
