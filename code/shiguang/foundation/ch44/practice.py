"""第 8 章练习 TODO：形状、单头、多头、位置、causal、块与分工表。

`tests/test_practice.py` 默认跳过这些测试；做完一个 TODO，删掉对应 skip，
再跑 `pytest`。L3 的 TODO 8–10 不计入统一验收。
"""

from __future__ import annotations


def attention_shapes() -> dict[str, tuple[int, ...]]:
    """TODO 1：返回一个 batch 的 x/q/k/v/scores/weights/output 形状。"""
    raise NotImplementedError("TODO 1：用 inspect 的读数填形状账本")


def scaled_attention_example():
    """TODO 2：用固定 Q/K/V 实现缩放点积注意力，返回 (output, weights)。"""
    raise NotImplementedError("TODO 2：写 scaled_dot_product_attention 并对照 2x2 例子")


def multi_head_shapes() -> dict[str, int | tuple[int, ...]]:
    """TODO 3：返回 d_model=8、heads=4 时的 d_head、参数量与输出形状。"""
    raise NotImplementedError("TODO 3：拆/拼多头并记录形状与参数量")


def sinusoidal_pe(max_len: int = 8, d_model: int = 8):
    """TODO 4：实现正弦位置编码，返回 (max_len, d_model) 张量。"""
    raise NotImplementedError("TODO 4：写 sinusoidal_positional_encoding")


def causal_prefix_diff() -> tuple[float, float]:
    """TODO 5：返回 (causal 前缀差, 双向前缀差)。"""
    raise NotImplementedError("TODO 5：写 causal mask 并做前缀不变测试")


def block_parameter_count() -> int:
    """TODO 6：返回本章 d_model=64、heads=4、d_ff=256 的两层分类器参数量。"""
    raise NotImplementedError("TODO 6：组装 pre-LN block 并数参数")


def bert_gpt_table() -> dict[str, dict[str, str]]:
    """TODO 7：返回 BERT/GPT 的 mask、训练目标、擅长任务。"""
    raise NotImplementedError("TODO 7：填表 8.7")


def long_range_plan() -> list[str]:
    """TODO 8（L3）：写长程依赖合成任务的标签规则、长度与 confound。"""
    raise NotImplementedError("TODO 8（L3，可选）：设计长程任务")


def position_extrapolation_plan() -> list[str]:
    """TODO 9（L3）：写位置外推实验的训练/评估长度与判定。"""
    raise NotImplementedError("TODO 9（L3，可选）：设计位置外推实验")


def attention_critique() -> list[str]:
    """TODO 10（L3）：写两条“attention 权重高但不等于解释”的理由。"""
    raise NotImplementedError("TODO 10（L3，可选）：注意力可解释性批判")
