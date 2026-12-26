"""第 1 章练习骨架：6 个必做 TODO + 3 个 L3 TODO。

默认不参与 pytest（tests/test_practice.py 标 skip）。做完一个就把对应的
skip 去掉，或在命令行手动调用。不要直接抄 nn_numpy.py；先自己写，再对照。
"""

from __future__ import annotations

import numpy as np
from nn_numpy import Params


def forward_todo(params: Params, x: np.ndarray) -> tuple[np.ndarray, dict[str, np.ndarray]]:
    """必做 2：按 §4 写前向，返回 a2 与缓存（X/z1/a1/z2/a2）。"""
    raise NotImplementedError("TODO: 实现 forward_todo")


def backward_todo(params: Params, cache: dict[str, np.ndarray], y: np.ndarray) -> Params:
    """必做 3/4：按 §5 的 1/n 口径写四个梯度。"""
    raise NotImplementedError("TODO: 实现 backward_todo")


def loss_reading(seed: int = 7) -> dict[str, float]:
    """必做 1：训练后返回 initial_loss/final_loss/accuracy。"""
    raise NotImplementedError("TODO: 跑 train，读出三个数")


def zero_init_report(seed: int = 7) -> dict[str, float]:
    """必做 5：复现全零初始化，返回 final_loss/accuracy。"""
    raise NotImplementedError("TODO: 用 zero=True 跑 train")


def lr_report(lr: float = 10.0, seed: int = 7) -> dict[str, float]:
    """必做 5：复现学习率过大，返回 final_loss/accuracy。"""
    raise NotImplementedError("TODO: 用大学习率跑 train")


def hidden_representation(params: Params, x: np.ndarray) -> np.ndarray:
    """必做 6：返回隐藏层输出 a1，形状 (n, n_hidden)。"""
    raise NotImplementedError("TODO: 返回 forward 缓存里的 a1")


def vanishing_gradient(depths: tuple[int, ...] = (1, 2, 4, 8)) -> list[float]:
    """L3 挑战 1：返回每个深度的第一层梯度范数。"""
    raise NotImplementedError("TODO: 加深 Sigmoid 隐藏层，记录梯度范数")


def softmax_todo(z: np.ndarray) -> np.ndarray:
    """L3 挑战 2：数值稳定的 softmax（先减每行最大值）。"""
    raise NotImplementedError("TODO: 实现 softmax_todo")


def scalar_autograd_demo() -> float:
    """L3 挑战 3：用最小标量 autograd 重跑一个 2-2-1 前向，返回 loss。"""
    raise NotImplementedError("TODO: 实现 Value 类并返回 loss")
