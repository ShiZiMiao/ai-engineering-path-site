"""C11 练习起点：4 个 TODO；tests/test_c11.py 在未实现时自动 skip，实现后按断言校验。

每个函数的输入输出格式写在 docstring 里；夹具是测试夹具，不是数据集；
练习只验证函数行为，不产生业务读数，也不是任何集群或模型评测结论。
"""

from __future__ import annotations


def ring_allreduce_bytes(group_size: int, size_bytes: float) -> float:
    """TODO 1：Ring All-Reduce 每卡发送/接收字节 = 2(N-1)/N × size_bytes；N<2 时为 0。

    输入：group_size 为正整数，size_bytes 为非负/正数。
    输出：float。约定：group_size < 1 或 size_bytes < 0 抛 ValueError。
    """
    raise NotImplementedError("TODO 1: ring_allreduce_bytes")


def message_time_ms(size_bytes: float, bandwidth_gb_s: float, latency_ms: float) -> float:
    """TODO 2：简化 α-β 消息时间 = latency_ms + size_bytes / (bandwidth_gb_s × 10^9) × 1000。

    输入：size_bytes >= 0，bandwidth_gb_s > 0，latency_ms >= 0。
    输出：毫秒 float。约定：非法数值抛 ValueError。
    """
    raise NotImplementedError("TODO 2: message_time_ms")


def checkpoint_total_time_s(
    total_steps: int,
    step_time_s: float,
    interval: int,
    save_time_s: float,
    num_faults: int,
    resume_time_s: float,
) -> float:
    """TODO 3：无故障时 总时间 = total_steps×step_time + 保存次数×save_time；
    每次故障再加 resume_time，并假定平均丢失 interval/2 步（重算）。

    保存次数 = max(0, (total_steps − 1) // interval)（最后一步不保存）。
    输入：total_steps ≥ 1，step_time_s > 0，interval ≥ 1，save_time_s ≥ 0，num_faults ≥ 0，resume_time_s ≥ 0。
    输出：秒 float。约定：非法数值抛 ValueError。
    """
    raise NotImplementedError("TODO 3: checkpoint_total_time_s")


def scaling_efficiency(scaling_mode: str, baseline_single_time_ms: float, t_iter_ms: float, gpus: int) -> float:
    """TODO 4：扩展效率：strong 为 (baseline / T_iter) / gpus；weak 为 baseline / T_iter。

    输入：scaling_mode ∈ {"strong", "weak"}；三个数值 > 0。
    输出：float。约定：非法模式或数值抛 ValueError。
    """
    raise NotImplementedError("TODO 4: scaling_efficiency")
