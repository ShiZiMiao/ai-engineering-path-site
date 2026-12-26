"""C0 练习起点：8 个 TODO；tests/test_practice.py 默认逐条 skip。"""

from __future__ import annotations

import numpy as np


def cross_entropy_with_grad(z: np.ndarray, y_idx: int) -> tuple[float, np.ndarray]:
    """TODO 1：返回 (loss, grad)；loss=-log softmax(z)[y_idx]，grad=softmax(z)-onehot。"""
    raise NotImplementedError("TODO 1: cross_entropy_with_grad")


def eig_2x2_symmetric(a: float, b: float, c: float) -> np.ndarray:
    """TODO 2：返回对称矩阵 [[a,b],[b,c]] 的特征值（升序）。"""
    raise NotImplementedError("TODO 2: eig_2x2_symmetric")


def condition_number(matrix: np.ndarray) -> float:
    """TODO 3：返回最大/最小奇异值之比。"""
    raise NotImplementedError("TODO 3: condition_number")


def is_convex_2d(h: np.ndarray) -> bool:
    """TODO 4：二阶判据，Hessian 半正定返回 True。"""
    raise NotImplementedError("TODO 4: is_convex_2d")


def batch_gradient_std(sigma2: float, batch: int) -> float:
    """TODO 5：单样本梯度方差 sigma2、批大小 batch，返回小批量梯度标准差。"""
    raise NotImplementedError("TODO 5: batch_gradient_std")


def stable_softmax(z: np.ndarray) -> np.ndarray:
    """TODO 6：减最大值的数值稳定 softmax。"""
    raise NotImplementedError("TODO 6: stable_softmax")


def kl_divergence(p: np.ndarray, q: np.ndarray) -> float:
    """TODO 7：D_KL(p||q)（自然对数，nats）。"""
    raise NotImplementedError("TODO 7: kl_divergence")


def lora_ratio(d: int, k: int, r: int) -> float:
    """TODO 8：ΔW = B(d×r)A(r×k) 的可训练参数比例 r(d+k)/(dk)。"""
    raise NotImplementedError("TODO 8: lora_ratio")
