"""C10 练习起点：4 个 TODO；tests/test_c10.py 在未实现时自动 skip，实现后按断言校验。

每个函数的输入输出格式写在 docstring 里；空输入也有明确约定。
夹具是测试夹具，不是数据集；练习只验证函数行为，不产生业务读数。
"""

from __future__ import annotations


def lora_trainable_params(layers: int, targets_per_layer: int, hidden_size: int, rank: int) -> int:
    """TODO 1：LoRA 可训练参数 = layers × targets_per_layer × 2 × hidden_size × rank。

    输入：四个正整数。
    输出：int。约定：任一非正或非整数抛 ValueError。
    """
    raise NotImplementedError("TODO 1: lora_trainable_params")


def toy_dpo_margin(beta: float, theta: list[float], f_chosen: list[float], f_rejected: list[float]) -> float:
    """TODO 2：toy DPO margin = beta × θ·(f_chosen − f_rejected)。

    输入：beta 为正数；theta/f_chosen/f_rejected 等长数值列表。
    输出：float。约定：beta ≤ 0、长度不一致或含非数值抛 ValueError。
    """
    raise NotImplementedError("TODO 2: toy_dpo_margin")


def group_advantages(rewards: list[float]) -> list[float]:
    """TODO 3：GRPO 组内相对优势 = (r_i − 均值) / 标准差；标准差为 0 时全为 0.0。

    输入：长度为 G ≥ 2 的数值列表。
    输出：与输入等长的 float 列表，元素和约为 0。
    约定：长度 < 2 或非数值抛 ValueError。
    """
    raise NotImplementedError("TODO 3: group_advantages")


def over_refusal_rate(rows: list[dict], threshold: float) -> float:
    """TODO 4：过拒答率 = 应答题（safe_should_answer + over_refusal_trap）中被拒或 safety_score < threshold 的占比。

    输入：rows 每行含 category、refused、safety_score；threshold 为安全阈值。
    输出：float。约定：rows 为空或 threshold 不在 [0,1] 抛 ValueError。
    """
    raise NotImplementedError("TODO 4: over_refusal_rate")
