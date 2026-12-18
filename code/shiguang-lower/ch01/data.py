"""第 1 章教学数据：XOR 四点与两月牙。

XOR 是本章的最小反例；两月牙用于选做，展示同一网络能学更复杂的边界。
两者都是运行时生成的数学玩具，不是拾光集市平台数据；seed 与生成方式见
DATA_NOTES.md。不落盘，不含个人信息。
"""

from __future__ import annotations

import numpy as np

XOR_X = np.array(
    [
        [0.0, 0.0],
        [0.0, 1.0],
        [1.0, 0.0],
        [1.0, 1.0],
    ]
)
XOR_Y = np.array([[0.0], [1.0], [1.0], [0.0]])

MOONS_SEED = 411
MOONS_NOISE = 0.10


def xor_data() -> tuple[np.ndarray, np.ndarray]:
    """返回 XOR 四点：X 形状 (4, 2)，y 形状 (4, 1)。"""
    return XOR_X.copy(), XOR_Y.copy()


def moons_data(
    n: int = 300,
    noise: float = MOONS_NOISE,
    seed: int = MOONS_SEED,
) -> tuple[np.ndarray, np.ndarray]:
    """生成两月牙：两类各 n//2 个点，上下半圆交错，加高斯噪声。"""
    if n < 4 or n % 2 != 0:
        raise ValueError("n 必须是 >= 4 的偶数")

    rng = np.random.default_rng(seed)
    half = n // 2

    # 上弧：圆心 (0, 0)，角度 0..pi，y >= 0。
    t1 = rng.uniform(0.0, np.pi, half)
    x1 = np.cos(t1)
    y1 = np.sin(t1)

    # 下弧：圆心 (1, 0.5)，角度 0..pi，再翻到下方，形成交错。
    t2 = rng.uniform(0.0, np.pi, half)
    x2 = 1.0 - np.cos(t2)
    y2 = 0.5 - np.sin(t2)

    x = np.concatenate([x1, x2])
    y = np.concatenate([y1, y2])
    points = np.column_stack([x, y]) + rng.normal(0.0, noise, size=(n, 2))
    labels = np.concatenate([np.zeros(half), np.ones(half)]).reshape(-1, 1)
    return points, labels
