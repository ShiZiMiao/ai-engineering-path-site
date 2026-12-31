"""C12 练习起点：4 个 TODO；tests/test_c12.py 在未实现时自动 skip，实现后按断言校验。

每个函数的输入输出格式写在 docstring 里；夹具是测试夹具，不是数据集；
练习只验证函数行为，不产生业务读数，也不是任何引擎性能或模型质量结论。
"""

from __future__ import annotations


def blocks_needed(tokens: int, block_size: int) -> int:
    """TODO 1：分页 KV 块数 = ceil(tokens / block_size)。

    输入：tokens ≥ 1，block_size ≥ 1。
    输出：int。约定：非法数值抛 ValueError。
    """
    raise NotImplementedError("TODO 1: blocks_needed")


def expected_tokens_per_step(gamma: int, accept_rate: float) -> float:
    """TODO 2：按前缀接受（首次拒绝即停）假设下期望每步产出 token 数 = 1 + Σ_{i=1}^{γ} α^i = (1 − α^(γ+1)) / (1 − α)；α == 1 时为 γ+1。

    输入：gamma ≥ 1，accept_rate ∈ [0, 1]。
    输出：float。约定：非法数值抛 ValueError。
    """
    raise NotImplementedError("TODO 2: expected_tokens_per_step")


def nearest_rank(values: list[float], p: float) -> float:
    """TODO 3：最近秩分位数（升序后第 ceil(p/100 × n) 个，1-based）；空列表抛 ValueError，p ∈ (0, 100]。

    输入：values 为非空数值列表，p ∈ (0, 100]。
    输出：float。约定：空列表或越界抛 ValueError。
    """
    raise NotImplementedError("TODO 3: nearest_rank")


def ring_factor(group_size: int) -> float:
    """TODO 4：All-Reduce 每卡相对张量字节的 send/recv 因子 = 2(N−1)/N；N=1 时为 0。

    输入：group_size 为正整数。
    输出：float。约定：group_size < 1 抛 ValueError。
    """
    raise NotImplementedError("TODO 4: ring_factor")
