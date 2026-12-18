"""第 5 章练习：把 TODO 补完，再删掉 tests/test_practice.py 对应的 skip。

必做 TODO 1–6 对应正文必做 1–6；L3 TODO 7–8 对应挑战 1–2。
"""

from __future__ import annotations

import math

import torch
from torch import Tensor


def generalization_gap_todo(train_loss: float, val_loss: float) -> float:
    """TODO（必做 1）：返回 val − train 的泛化差距。"""
    raise NotImplementedError("补全 generalization_gap_todo")


def is_no_decay_todo(name: str, ndim: int) -> bool:
    """TODO（必做 2）：判断参数是否应放进 no-decay 组。"""
    raise NotImplementedError("补全 is_no_decay_todo")


def inverted_dropout_scale_todo(p: float) -> float:
    """TODO（必做 3）：返回训练时的 inverted dropout 缩放系数。"""
    raise NotImplementedError("补全 inverted_dropout_scale_todo")


def manual_layer_norm_todo(
    x: Tensor,
    weight: Tensor,
    bias: Tensor,
    eps: float = 1e-5,
) -> Tensor:
    """TODO（必做 4）：按最后一维实现 LayerNorm。"""
    raise NotImplementedError("补全 manual_layer_norm_todo")


def warmup_cosine_factor_todo(
    step: int,
    total_steps: int,
    warmup_steps: int,
) -> float:
    """TODO（必做 5）：返回 warmup+cosine 在某个 step 的倍数。"""
    raise NotImplementedError("补全 warmup_cosine_factor_todo")


def summarize_ablation_todo(values: list[float]) -> tuple[float, float]:
    """TODO（必做 6）：返回均值与样本标准差；单值 std=0。"""
    raise NotImplementedError("补全 summarize_ablation_todo")


def manual_adamw_step_todo(
    param: Tensor,
    grad: Tensor,
    m: Tensor,
    v: Tensor,
    *,
    step: int,
    lr: float,
    beta1: float = 0.9,
    beta2: float = 0.999,
    eps: float = 1e-8,
    weight_decay: float = 0.01,
) -> tuple[Tensor, Tensor, Tensor]:
    """TODO（L3 挑战 1）：一步 AdamW，返回新参数、m、v。"""
    raise NotImplementedError("补全 manual_adamw_step_todo")


def manual_batch_norm_todo(
    x: Tensor,
    eps: float = 1e-5,
) -> tuple[Tensor, Tensor, Tensor]:
    """TODO（L3 挑战 2）：返回 (归一化结果, batch mean, batch var)。"""
    raise NotImplementedError("补全 manual_batch_norm_todo")


def entropy_baseline_todo(p: float) -> float:
    """示例：不平衡二分类的 BCE 随机基线；补完可用于检查。"""
    if p <= 0.0 or p >= 1.0:
        return 0.0
    return -(p * math.log(p) + (1.0 - p) * math.log(1.0 - p))


def zero_like_example(x: Tensor) -> Tensor:
    """示例：返回同形状的零张量；练习从这行下面开始写。"""
    return torch.zeros_like(x)
