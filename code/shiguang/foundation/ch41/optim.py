"""第 5 章优化器与学习率调度。

优化器只包装本章比较的四种：SGD、SGD+momentum、Adam、AdamW。参数组按
常见做法把 bias 与 norm 的 γ/β 放进 no-decay 组；weight decay 在 SGD 里
等价于 L2，在 Adam/AdamW 里差别见正文 §6。调度按 optimizer step 计，
warmup/cosine 只改变学习率的倍数。
"""

from __future__ import annotations

import math

import torch
import torch.nn as nn


def is_no_decay(name: str, param: torch.nn.Parameter) -> bool:
    """bias、norm 的 γ/β 以及一维参数不做 weight decay。"""
    return param.ndim <= 1 or name.endswith(".bias") or "norm" in name.lower()


def make_param_groups(
    model: nn.Module,
    weight_decay: float,
) -> list[dict[str, object]]:
    """按是否 decay 分成两组；返回可直接交给 optimizer 的列表。"""
    if weight_decay < 0.0:
        raise ValueError("weight_decay 必须 >= 0")
    decay: list[nn.Parameter] = []
    no_decay: list[nn.Parameter] = []
    for name, param in model.named_parameters():
        if not param.requires_grad:
            continue
        if is_no_decay(name, param):
            no_decay.append(param)
        else:
            decay.append(param)

    groups: list[dict[str, object]] = []
    if decay:
        groups.append({"params": decay, "weight_decay": weight_decay})
    if no_decay:
        groups.append({"params": no_decay, "weight_decay": 0.0})
    return groups


def make_optimizer(
    model: nn.Module,
    name: str,
    lr: float,
    weight_decay: float = 0.0,
) -> torch.optim.Optimizer:
    """构造本章四种优化器之一；参数组里已带 weight_decay。"""
    if lr <= 0.0:
        raise ValueError("lr 必须 > 0")
    groups = make_param_groups(model, weight_decay)
    if name == "sgd":
        return torch.optim.SGD(groups, lr=lr)
    if name == "momentum":
        return torch.optim.SGD(groups, lr=lr, momentum=0.9)
    if name == "adam":
        return torch.optim.Adam(groups, lr=lr)
    if name == "adamw":
        return torch.optim.AdamW(groups, lr=lr)
    raise ValueError(f"未知 optimizer: {name}")


def make_scheduler(
    optimizer: torch.optim.Optimizer,
    kind: str,
    total_steps: int,
    warmup_frac: float = 0.1,
) -> torch.optim.lr_scheduler.LRScheduler:
    """按 step 的 constant/cosine/warmup-cosine 调度。"""
    if total_steps < 1:
        raise ValueError("total_steps 必须 >= 1")
    if not 0.0 <= warmup_frac < 1.0:
        raise ValueError("warmup_frac 必须在 [0, 1) 之间")

    if kind == "constant":
        return torch.optim.lr_scheduler.LambdaLR(optimizer, lambda step: 1.0)

    if kind == "cosine":

        def cosine(step: int) -> float:
            progress = min(max(step, 0), total_steps) / total_steps
            return 0.5 * (1.0 + math.cos(math.pi * progress))

        return torch.optim.lr_scheduler.LambdaLR(optimizer, cosine)

    if kind == "warmup-cosine":
        warmup_steps = max(1, int(total_steps * warmup_frac))
        decay_steps = max(1, total_steps - warmup_steps)

        def warmup_cosine(step: int) -> float:
            if step < warmup_steps:
                return (step + 1) / warmup_steps
            progress = min((step - warmup_steps) / decay_steps, 1.0)
            return 0.5 * (1.0 + math.cos(math.pi * progress))

        return torch.optim.lr_scheduler.LambdaLR(optimizer, warmup_cosine)

    raise ValueError(f"未知 schedule: {kind}")


def current_lr(optimizer: torch.optim.Optimizer) -> float:
    """当前第一个参数组的学习率；本章所有组共享同一个 lr。"""
    return float(optimizer.param_groups[0]["lr"])
