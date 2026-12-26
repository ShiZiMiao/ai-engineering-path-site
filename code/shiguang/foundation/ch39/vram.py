"""第 3 章显存账本：参数、梯度、优化器状态、激活值与临时开销。

公式是粗略上界，用于建立预算直觉；实测以 max_memory_allocated 为准。
`param_dtype` 决定参数/梯度/优化器状态的字节数；AMP 训练通常让它们
保持 FP32，只把激活值/部分计算降到 FP16/BF16，所以单独给
`activation_dtype`，不要用一个 dtype 混算整本账。
"""

from __future__ import annotations

DTYPE_BYTES = {"fp32": 4, "fp16": 2, "bf16": 2}
# 优化器状态：无 momentum 的 SGD 为 0 份；Adam 的 m/v 共 2 份。
OPTIMIZER_STATE_FACTOR = {"sgd": 0, "adam": 2}


def _check_dtype(dtype: str) -> None:
    if dtype not in DTYPE_BYTES:
        raise ValueError(f"未知 dtype: {dtype}；可选 {sorted(DTYPE_BYTES)}")


def _bytes(n_params: int, dtype: str) -> int:
    _check_dtype(dtype)
    return n_params * DTYPE_BYTES[dtype]


def estimate_activation_bytes(
    batch_size: int,
    hidden: int,
    depth: int,
    dtype: str = "fp32",
    factor: int = 2,
) -> int:
    """粗估激活值：每层保存输入/输出，按 batch×hidden×depth×字节×factor。"""
    if batch_size < 1 or hidden < 1 or depth < 1:
        raise ValueError("batch_size/hidden/depth 必须 >= 1")
    _check_dtype(dtype)
    return batch_size * hidden * depth * DTYPE_BYTES[dtype] * factor


def estimate_training_bytes(
    n_params: int,
    batch_size: int,
    hidden: int,
    depth: int,
    *,
    param_dtype: str = "fp32",
    activation_dtype: str = "fp32",
    optimizer: str = "adam",
    activation_factor: int = 2,
    overhead_ratio: float = 0.15,
) -> dict[str, int]:
    """返回四笔主账 + 临时开销（字节）：params/grads/optimizer/activations/overhead/total。"""
    if n_params < 0:
        raise ValueError("n_params 必须 >= 0")
    if optimizer not in OPTIMIZER_STATE_FACTOR:
        raise ValueError(f"未知 optimizer: {optimizer}；可选 {sorted(OPTIMIZER_STATE_FACTOR)}")
    if not 0.0 <= overhead_ratio < 1.0:
        raise ValueError("overhead_ratio 必须在 [0, 1) 内")

    params = _bytes(n_params, param_dtype)
    grads = _bytes(n_params, param_dtype)
    optimizer_bytes = _bytes(n_params, param_dtype) * OPTIMIZER_STATE_FACTOR[optimizer]
    activations = estimate_activation_bytes(
        batch_size, hidden, depth, activation_dtype, activation_factor
    )
    subtotal = params + grads + optimizer_bytes + activations
    overhead = int(subtotal * overhead_ratio)
    return {
        "params": params,
        "grads": grads,
        "optimizer": optimizer_bytes,
        "activations": activations,
        "overhead": overhead,
        "total": subtotal + overhead,
    }


def format_bytes(n_bytes: int) -> str:
    """把字节数格式化为 B/KB/MB/GB（一位小数）。"""
    value = float(n_bytes)
    for unit in ("B", "KB", "MB", "GB"):
        if value < 1024.0 or unit == "GB":
            return f"{value:.1f} {unit}"
        value /= 1024.0
    return f"{value:.1f} GB"
