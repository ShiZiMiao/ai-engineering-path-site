"""第 6 章形状与手写算子：卷积输出尺寸、单层卷积、max pooling、感受野。

这些函数只处理单样本 (C,H,W)，用于把公式和 PyTorch 的结果对上；
完整训练仍用 nn.Conv2d/nn.MaxPool2d。手写实现不追求速度。
"""

from __future__ import annotations

from collections.abc import Sequence

import torch
import torch.nn.functional as F
from torch import Tensor


def conv_output_size(
    size: int,
    kernel: int,
    *,
    padding: int = 0,
    stride: int = 1,
    dilation: int = 1,
) -> int:
    """PyTorch 的卷积输出尺寸公式（向下取整）。"""
    if size < 1 or kernel < 1 or stride < 1 or dilation < 1 or padding < 0:
        raise ValueError("size/kernel/stride/dilation 必须为正，padding 不能为负")
    effective = dilation * (kernel - 1) + 1
    return (size + 2 * padding - effective) // stride + 1


def manual_conv2d(
    image: Tensor,
    weight: Tensor,
    bias: Tensor | None = None,
    *,
    padding: int = 0,
    stride: int = 1,
) -> Tensor:
    """单样本 (C,H,W) 的二维互相关；weight 形状 (out,in,kH,kW)。

    深度学习框架里的“卷积”是互相关：不翻转 kernel。这里按同一口径
    实现，方便与 F.conv2d/nn.Conv2d 对照。
    """
    if image.ndim != 3:
        raise ValueError("image 必须是 (C,H,W)")
    if weight.ndim != 4:
        raise ValueError("weight 必须是 (out,in,kH,kW)")
    if image.shape[0] != weight.shape[1]:
        raise ValueError("image 的通道数与 weight 的 in_channels 不一致")
    if bias is not None and bias.shape[0] != weight.shape[0]:
        raise ValueError("bias 的长度必须等于 out_channels")

    if padding:
        image = F.pad(image, (padding, padding, padding, padding))
    out_channels, _, kernel_h, kernel_w = weight.shape
    out_h = conv_output_size(image.shape[1], kernel_h, stride=stride)
    out_w = conv_output_size(image.shape[2], kernel_w, stride=stride)
    output = torch.zeros((out_channels, out_h, out_w), dtype=image.dtype)

    for out_channel in range(out_channels):
        for row in range(out_h):
            top = row * stride
            for col in range(out_w):
                left = col * stride
                patch = image[:, top : top + kernel_h, left : left + kernel_w]
                value = (patch * weight[out_channel]).sum()
                if bias is not None:
                    value = value + bias[out_channel]
                output[out_channel, row, col] = value
    return output


def manual_max_pool2d(image: Tensor, kernel: int = 2, stride: int | None = None) -> Tensor:
    """单样本 (C,H,W) 的最大池化；不做 padding/ceil_mode。"""
    if image.ndim != 3:
        raise ValueError("image 必须是 (C,H,W)")
    if kernel < 1:
        raise ValueError("kernel 必须 >= 1")
    step = kernel if stride is None else stride
    if step < 1:
        raise ValueError("stride 必须 >= 1")
    out_h = conv_output_size(image.shape[1], kernel, stride=step)
    out_w = conv_output_size(image.shape[2], kernel, stride=step)
    output = torch.empty((image.shape[0], out_h, out_w), dtype=image.dtype)
    for row in range(out_h):
        top = row * step
        for col in range(out_w):
            left = col * step
            window = image[:, top : top + kernel, left : left + kernel]
            output[:, row, col] = window.amax(dim=(-2, -1))
    return output


def receptive_field(layers: Sequence[tuple[int, int]]) -> list[int]:
    """按 (kernel, stride) 序列递推每层后的感受野。

    只考虑 conv/pool 的 kernel 与 stride；padding 不改变感受野的
    递推，边界效应另外说明。
    """
    current = 1
    jump = 1
    result: list[int] = []
    for kernel, stride in layers:
        if kernel < 1 or stride < 1:
            raise ValueError("kernel/stride 必须 >= 1")
        current = current + (kernel - 1) * jump
        jump *= stride
        result.append(current)
    return result


def gap_receptive_field(last_rf: int, feature_size: int, jump: int) -> int:
    """全局平均池化覆盖整个 feature map 后的理论感受野（未按输入截断）。"""
    if feature_size < 1 or jump < 1:
        raise ValueError("feature_size/jump 必须 >= 1")
    return last_rf + (feature_size - 1) * jump
