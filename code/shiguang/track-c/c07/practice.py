"""C7 练习入口：TODO 练习，pytest 默认 skip。"""

from __future__ import annotations


def model_state_gb(total_params: float, bytes_per_param: int, zero_stage: int, dp: int) -> float:
    """按 16 B/参数 与 ZeRO 阶段算每卡模型状态（十进制 GB）。"""
    raise NotImplementedError


def activation_gb(
    micro_batch: int,
    seq_len: int,
    hidden: int,
    layers: int,
    param_bytes: int,
    factor: float,
) -> float:
    """激活粗估公式。"""
    raise NotImplementedError


def global_batch_size(micro_batch: int, grad_accum: int, dp: int) -> int:
    """全局批 = micro-batch x 梯度累积 x DP。"""
    raise NotImplementedError


def bubble(pp: int, micro_batches: int) -> float:
    """理想流水线气泡比例。"""
    raise NotImplementedError
