"""第 3 章练习：把 TODO 补完，再删掉 tests/test_practice.py 对应的 skip。

必做 TODO 对应正文必做 1、3、5；L3 TODO 对应挑战 1–3。
"""

from __future__ import annotations

import torch
import torch.nn as nn
from torch import Tensor
from vram import DTYPE_BYTES


def activation_bytes_todo(
    batch_size: int,
    hidden: int,
    depth: int,
    dtype: str = "fp32",
    factor: int = 2,
) -> int:
    """TODO（必做 1）：按 batch×hidden×depth×字节×factor 估算激活值。"""
    raise NotImplementedError("补全 activation_bytes_todo")


def format_bytes_todo(n_bytes: int) -> str:
    """TODO（必做 1）：把字节数格式化为 B/KB/MB/GB，保留一位小数。"""
    raise NotImplementedError("补全 format_bytes_todo")


def optimizer_steps_todo(n_samples: int, batch_size: int, accum_steps: int) -> int:
    """TODO（必做 3）：返回一个 epoch 的 optimizer.step() 次数。"""
    raise NotImplementedError("补全 optimizer_steps_todo")


def accumulation_equivalent_todo(
    micro_batch: int,
    accum_steps: int,
    big_batch: int,
) -> bool:
    """TODO（必做 3）：判断 micro×accum 是否等于 big batch。"""
    raise NotImplementedError("补全 accumulation_equivalent_todo")


def fix_oom_config_todo(
    batch_size: int,
    amp: bool,
    accum_steps: int,
) -> dict[str, int | bool]:
    """TODO（必做 5）：给出一个更省显存的配置：减 batch、开 AMP、增累积。"""
    raise NotImplementedError("补全 fix_oom_config_todo")


def checkpointed_forward_todo(model: nn.Module, x: Tensor) -> Tensor:
    """TODO（L3 挑战 1）：用 torch.utils.checkpoint 包住一段前向。"""
    raise NotImplementedError("补全 checkpointed_forward_todo")


def memory_summary_todo() -> str:
    """TODO（L3 挑战 2）：CUDA 可用时返回 memory_summary，否则返回说明。"""
    raise NotImplementedError("补全 memory_summary_todo")


def auto_degrade_todo(
    attempts: int,
    batch_size: int,
    accum_steps: int,
) -> list[dict[str, int]]:
    """TODO（L3 挑战 3）：生成 OOM 自动降级配置列表。"""
    raise NotImplementedError("补全 auto_degrade_todo")


def dtype_bytes_todo(dtype: str) -> int:
    """示例：查 DTYPE_BYTES；补 TODO 时可参考。"""
    if dtype not in DTYPE_BYTES:
        raise ValueError(f"未知 dtype: {dtype}")
    return DTYPE_BYTES[dtype]


def parameter_count_todo(model: nn.Module) -> int:
    """示例：数可训练参数。"""
    return sum(p.numel() for p in model.parameters() if p.requires_grad)


def cuda_available_todo() -> bool:
    """示例：CUDA 是否可用。"""
    return torch.cuda.is_available()
