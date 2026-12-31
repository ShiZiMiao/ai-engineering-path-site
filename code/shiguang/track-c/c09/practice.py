"""C9 练习起点：4 个 TODO；tests/test_c09.py 在未实现时自动 skip，实现后按断言校验。

每个函数的输入输出格式写在 docstring 里；空输入也有明确约定。
夹具是测试夹具，不是数据集；练习只验证函数行为，不产生业务读数。
"""

from __future__ import annotations


def temperature_weights(weights: dict[str, float], temperature: float) -> dict[str, float]:
    """TODO 1：温度采样 p_i ∝ normalized_i ** temperature，最后归一化。

    输入：weights 为正权重字典；temperature 为正数。
    输出：和为 1 的字典。
    约定：空字典、非正权重、非正 temperature 抛 ValueError。
    """
    raise NotImplementedError("TODO 1: temperature_weights")


def effective_epochs(expected_tokens: float, unique_tokens: int) -> float:
    """TODO 2：有效轮次 = 预期消耗 token / 领域唯一 token 数。

    输入：expected_tokens >= 0；unique_tokens 为正整数。
    输出：float。约定：expected_tokens 为负或 unique_tokens 非正抛 ValueError。
    """
    raise NotImplementedError("TODO 2: effective_epochs")


def scale_params(train_len: int, target_len: int, rope_theta: float, head_dim: int) -> dict[str, float]:
    """TODO 3：长上下文位置缩放参数。

    输入：train_len、target_len、head_dim 为正整数；rope_theta 为正数。
    输出：{"pi_scale": train_len/target_len,
          "linear_factor": target_len/train_len,
          "ntk_theta": rope_theta * linear_factor ** (head_dim/(head_dim-2))}。
    约定：target_len <= train_len 或非正参数抛 ValueError。
    """
    raise NotImplementedError("TODO 3: scale_params")


def attention_pairs(layers: int, heads: int, seq_len: int) -> int:
    """TODO 4：因果注意力对数 = layers × heads × T × (T + 1) / 2。

    输入：layers、heads、seq_len 为正整数。
    输出：int。约定：任一非正抛 ValueError。
    """
    raise NotImplementedError("TODO 4: attention_pairs")
