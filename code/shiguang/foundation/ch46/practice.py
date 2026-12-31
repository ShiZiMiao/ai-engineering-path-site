"""第 10 章练习 TODO：下一 token 错位、交叉熵/困惑度、幂律拟合、路由与污染检查。

`tests/test_practice.py` 默认跳过这些测试；做完一个 TODO，删掉对应 skip，
再跑 `pytest`。L3 的 TODO 9–12 不计入 L2 验收。
"""

from __future__ import annotations

from typing import Sequence

import torch
from torch.nn import functional as F


def shift_for_lm(ids: Sequence[int]) -> tuple[list[int], list[int]]:
    """TODO 1：把一条 id 序列错一位，返回 (inputs, targets)。"""
    raise NotImplementedError("TODO 1：实现下一 token 的输入/目标错位")


def cross_entropy_from_logits(logits: torch.Tensor, target: int) -> torch.Tensor:
    """TODO 2：单个位置的交叉熵；logits 形状 (V,)，target 是正确 token 的 id。"""
    raise NotImplementedError("TODO 2：实现单 token 交叉熵")


def perplexity(loss: float | torch.Tensor) -> float:
    """TODO 3：困惑度 = exp(平均交叉熵)。"""
    raise NotImplementedError("TODO 3：实现 perplexity")


def fit_power_law(points: Sequence[tuple[float, float]]) -> tuple[float, float]:
    """TODO 4：对 (参数量, 损失) 做 log-log 拟合，返回 (斜率, 截距)。"""
    raise NotImplementedError("TODO 4：实现 log-log 拟合")


def mixture_counts(weights: dict[str, float], n_docs: int) -> dict[str, int]:
    """TODO 5：按权重把 n_docs 分给各领域；返回整数计数，和必须等于 n_docs。"""
    raise NotImplementedError("TODO 5：实现配比计数")


def top1_expert(router_logits: torch.Tensor) -> torch.Tensor:
    """TODO 6：每个 token 选 gate 最大的专家，返回 (N,) 的 id。"""
    raise NotImplementedError("TODO 6：实现 top-1 路由")


def active_parameter_count(
    router_params: int,
    expert_params: int,
    n_experts: int,
    top_k: int,
) -> int:
    """TODO 7：单个 token 的激活参数 = router + top_k 个专家。"""
    raise NotImplementedError("TODO 7：计算激活参数")


def leak_fraction(train_texts: Sequence[str], val_texts: Sequence[str], n: int = 3) -> float:
    """TODO 8：验证集 n-gram 中出现在训练集的比例。"""
    raise NotImplementedError("TODO 8：实现 n-gram 污染检查")


def two_dimensional_fit_plan() -> list[str]:
    """TODO 9（L3）：写 2D scaling（N 与 D）的实验设计。"""
    raise NotImplementedError("TODO 9（L3，可选）：设计 2D scaling 拟合")


def top2_routing_plan() -> list[str]:
    """TODO 10（L3）：写 top-2 路由的改动与观察项。"""
    raise NotImplementedError("TODO 10（L3，可选）：设计 top-2 路由实验")


def moe_training_plan() -> list[str]:
    """TODO 11（L3）：写 tiny MoE 训练与路由坍塌检查。"""
    raise NotImplementedError("TODO 11（L3，可选）：设计 tiny MoE 训练")


def canary_plan() -> list[str]:
    """TODO 12（L3）：写 canary/去污染检查步骤。"""
    raise NotImplementedError("TODO 12（L3，可选）：设计 canary 检查")


# 给测试用的参考实现形状提示：不要在 TODO 未完成时调用这些函数。
def _reference_cross_entropy(logits: torch.Tensor, target: int) -> torch.Tensor:
    return F.cross_entropy(logits.unsqueeze(0), torch.tensor([target]))
