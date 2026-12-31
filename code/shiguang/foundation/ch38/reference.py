"""第 1 章的解析前向/反向，供第 2 章 autograd 逐项对照。

这里刻意保留第 1 章的参数字典布局：W1 (2, 2)、b1 (2,)、W2 (2, 1)、
b2 (1,)，前向是 x @ W1 + b1。PyTorch 的 nn.Linear 把权重存成
(out_features, in_features)，所以对照时要把 W1/W2 转置后装进 Linear。
"""

from __future__ import annotations

import numpy as np

type Params = dict[str, np.ndarray]

PARAM_KEYS = ("W1", "b1", "W2", "b2")


def sigmoid(z: np.ndarray) -> np.ndarray:
    """把任意实数压到 (0, 1)；裁剪 z 只为避免 exp 溢出。"""
    z = np.clip(np.asarray(z, dtype=float), -500.0, 500.0)
    return 1.0 / (1.0 + np.exp(-z))


def hand_params() -> Params:
    """第 1 章 §3 的 OR/NAND -> AND 权重放大 4 倍。"""
    return {
        "W1": np.array([[4.0, -4.0], [4.0, -4.0]]),
        "b1": np.array([-2.0, 6.0]),
        "W2": np.array([[4.0], [4.0]]),
        "b2": np.array([-6.0]),
    }


def forward(params: Params, x: np.ndarray) -> tuple[np.ndarray, dict[str, np.ndarray]]:
    """前向：返回 a2 (n, 1) 与缓存（X/z1/a1/z2/a2）。"""
    x = np.asarray(x, dtype=float)
    z1 = x @ params["W1"] + params["b1"]
    a1 = sigmoid(z1)
    z2 = a1 @ params["W2"] + params["b2"]
    a2 = sigmoid(z2)
    cache = {"X": x, "z1": z1, "a1": a1, "z2": z2, "a2": a2}
    return a2, cache


def bce_loss(y: np.ndarray, a2: np.ndarray) -> float:
    """二分类交叉熵；p 裁剪到 [1e-12, 1-1e-12] 防 log(0)。"""
    p = np.clip(np.asarray(a2, dtype=float), 1e-12, 1.0 - 1e-12)
    y = np.asarray(y, dtype=float)
    return float(-np.mean(y * np.log(p) + (1.0 - y) * np.log(1.0 - p)))


def backward(params: Params, cache: dict[str, np.ndarray], y: np.ndarray) -> Params:
    """反向传播：按 1/n 口径返回四个梯度，形状与参数一致。"""
    x, a1, a2 = cache["X"], cache["a1"], cache["a2"]
    n = x.shape[0]
    y = np.asarray(y, dtype=float)

    delta2 = a2 - y
    d_w2 = a1.T @ delta2 / n
    d_b2 = delta2.mean(axis=0)

    delta1 = (delta2 @ params["W2"].T) * a1 * (1.0 - a1)
    d_w1 = x.T @ delta1 / n
    d_b1 = delta1.mean(axis=0)

    return {"W1": d_w1, "b1": d_b1, "W2": d_w2, "b2": d_b2}
