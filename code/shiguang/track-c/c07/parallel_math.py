"""C7：并行切分的结构算术（乘积、整除、全局批、气泡、通信方向）。"""

from __future__ import annotations

COMM_NOTES = {
    "dp": "反向全归约（All-Reduce）梯度",
    "tp": "每层前后向全归约（All-Reduce）激活，通信最频繁",
    "pp": "层间点对点（P2P）传激活",
    "zero": "按阶段多出 reduce-scatter / all-gather 类通信（细节见 C11）",
}


def check_layout(
    dp: int,
    tp: int,
    pp: int,
    world_size: int,
    layers: int,
    heads: int,
    intermediate: int = 11008,
) -> dict:
    """检查 dp x tp x pp 与卡数、层数/头数/中间维度整除约束。"""
    return {
        "dp_tp_pp": dp * tp * pp,
        "world_size": world_size,
        "world_size_ok": dp * tp * pp == world_size,
        "pp_divisible": pp > 0 and layers % pp == 0,
        "tp_divisible": tp > 0 and heads % tp == 0,
        "tp_intermediate_divisible": tp > 0 and intermediate % tp == 0,
    }


def global_batch(micro_batch: int, grad_accum: int, dp: int) -> int:
    """全局批 = micro-batch x 梯度累积 x 数据并行大小。"""
    return micro_batch * grad_accum * dp


def bubble_fraction(pp: int, micro_batches: int) -> float:
    """理想流水线气泡比例：(p-1)/(p-1+m)，p 为阶段数，m 为填入的 micro-batch 数。"""
    if micro_batches <= 0:
        raise ValueError("micro_batches must be > 0")
    if pp <= 1:
        return 0.0
    return (pp - 1) / (pp - 1 + micro_batches)
