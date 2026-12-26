"""第 2 章教学数据：XOR 四点与两月牙。

XOR 四点用于机制检验与 autograd 逐项对照；两月牙用于 Dataset/DataLoader、
mini-batch 与 train/val 曲线。两者都是运行时生成的数学玩具，不是拾光集市
平台数据；seed 与切分方式见 DATA_NOTES.md，不落盘，不含个人信息。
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
    """生成两月牙：两类各 n//2 个点，上下半圆交错，加高斯噪声。

    生成方式与第 1 章 data.py 相同，便于两章读数对照；本章不跨章 import。
    """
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


def split_train_val(
    x: np.ndarray,
    y: np.ndarray,
    val_ratio: float = 0.2,
    seed: int = 7,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """按类别分层切分训练/验证集，返回 x_train, y_train, x_val, y_val。

    只做 train/val；本章不设最终 test。每个类别各自切 val_ratio，
    因此两类在训练/验证里的比例一致。
    """
    if not 0.0 < val_ratio < 1.0:
        raise ValueError("val_ratio 必须在 (0, 1) 之间")
    if x.shape[0] != y.shape[0]:
        raise ValueError("x 与 y 的样本数不一致")

    rng = np.random.default_rng(seed)
    labels = y.reshape(-1).astype(int)
    train_idx: list[int] = []
    val_idx: list[int] = []

    for label in (0, 1):
        idx = np.flatnonzero(labels == label)
        if len(idx) < 2:
            raise ValueError(f"类别 {label} 的样本太少，无法切分")
        rng.shuffle(idx)
        n_val = int(round(len(idx) * val_ratio))
        n_val = min(max(n_val, 1), len(idx) - 1)
        val_idx.extend(int(i) for i in idx[:n_val])
        train_idx.extend(int(i) for i in idx[n_val:])

    train_idx = np.array(sorted(train_idx), dtype=int)
    val_idx = np.array(sorted(val_idx), dtype=int)
    return x[train_idx], y[train_idx], x[val_idx], y[val_idx]


def load_data(name: str) -> tuple[np.ndarray, np.ndarray]:
    """按名字取数据；xor 用于机制检验，moons 用于数据管道。"""
    if name == "xor":
        return xor_data()
    if name == "moons":
        return moons_data()
    raise ValueError(f"未知数据: {name}")
