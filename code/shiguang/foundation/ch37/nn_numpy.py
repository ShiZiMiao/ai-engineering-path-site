"""两层神经网络（2 输入 - n_hidden 隐藏 - 1 输出）的 NumPy 实现。

前向、BCE、反向传播与训练循环都在这里；训练用全量梯度下降，便于把
§5 的手推公式和代码逐行对上。1/n 口径：delta = a - y，四个梯度末尾除以 n，
偏置用 mean（等价于除以 n）。
"""

from __future__ import annotations

import numpy as np

type Params = dict[str, np.ndarray]

PARAM_KEYS = ("W1", "b1", "W2", "b2")


def sigmoid(z: np.ndarray) -> np.ndarray:
    """把任意实数压到 (0, 1)；裁剪 z 只为避免 exp 溢出。"""
    z = np.clip(np.asarray(z, dtype=float), -500.0, 500.0)
    return 1.0 / (1.0 + np.exp(-z))


def init_params(
    n_in: int = 2,
    n_hidden: int = 2,
    n_out: int = 1,
    seed: int = 7,
    scale: float = 1.0,
    zero: bool = False,
) -> Params:
    """随机初始化；zero=True 用于复现全零初始化失败。"""
    if zero:
        return {
            "W1": np.zeros((n_in, n_hidden)),
            "b1": np.zeros(n_hidden),
            "W2": np.zeros((n_hidden, n_out)),
            "b2": np.zeros(n_out),
        }

    rng = np.random.default_rng(seed)
    return {
        "W1": rng.normal(0.0, scale, size=(n_in, n_hidden)),
        "b1": np.zeros(n_hidden),
        "W2": rng.normal(0.0, scale, size=(n_hidden, n_out)),
        "b2": np.zeros(n_out),
    }


def hand_params() -> Params:
    """§3 的 OR/NAND -> AND 权重放大 4 倍，供 §4 前向与 §5 手算使用。"""
    return {
        "W1": np.array([[4.0, -4.0], [4.0, -4.0]]),
        "b1": np.array([-2.0, 6.0]),
        "W2": np.array([[4.0], [4.0]]),
        "b2": np.array([-6.0]),
    }


def forward(params: Params, x: np.ndarray) -> tuple[np.ndarray, dict[str, np.ndarray]]:
    """前向：返回 a2 (n, 1) 与缓存（反向传播复用）。"""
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


def update(params: Params, grads: Params, lr: float) -> Params:
    """梯度下降一步：theta <- theta - lr * grad。"""
    return {key: params[key] - lr * grads[key] for key in PARAM_KEYS}


def train(
    x: np.ndarray,
    y: np.ndarray,
    epochs: int = 10_000,
    lr: float = 0.5,
    seed: int = 7,
    n_hidden: int = 2,
    scale: float = 1.0,
    zero: bool = False,
) -> tuple[Params, list[float]]:
    """全量梯度下降；返回最终参数与每个 epoch 的 loss（含最后更新后的读一次）。"""
    if epochs < 1:
        raise ValueError("epochs 必须 >= 1")

    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    params = init_params(
        n_in=x.shape[1],
        n_hidden=n_hidden,
        n_out=y.shape[1],
        seed=seed,
        scale=scale,
        zero=zero,
    )

    losses: list[float] = []
    for _ in range(epochs):
        a2, cache = forward(params, x)
        losses.append(bce_loss(y, a2))
        grads = backward(params, cache, y)
        params = update(params, grads, lr)

    a2, _ = forward(params, x)
    losses.append(bce_loss(y, a2))
    return params, losses


def predict(params: Params, x: np.ndarray) -> np.ndarray:
    """阈值 0.5 的二分类预测，形状 (n, 1)，取值 0/1。"""
    a2, _ = forward(params, x)
    return (a2 >= 0.5).astype(int)


def numeric_grad(
    params: Params,
    x: np.ndarray,
    y: np.ndarray,
    key: str,
    eps: float = 1e-5,
) -> np.ndarray:
    """中心差分：对 params[key] 的每个元素单独扰动。"""
    work = {name: value.copy() for name, value in params.items()}
    grad = np.zeros_like(work[key], dtype=float)
    it = np.nditer(work[key], flags=["multi_index"])
    while not it.finished:
        idx = it.multi_index
        old = float(work[key][idx])

        work[key][idx] = old + eps
        a_plus, _ = forward(work, x)
        loss_plus = bce_loss(y, a_plus)

        work[key][idx] = old - eps
        a_minus, _ = forward(work, x)
        loss_minus = bce_loss(y, a_minus)

        work[key][idx] = old
        grad[idx] = (loss_plus - loss_minus) / (2.0 * eps)
        it.iternext()
    return grad


def grad_check(
    params: Params,
    x: np.ndarray,
    y: np.ndarray,
    eps: float = 1e-5,
) -> dict[str, float]:
    """返回每个参数的最大相对误差；< 1e-6 视为通过。"""
    _, cache = forward(params, x)
    analytic = backward(params, cache, y)
    report: dict[str, float] = {}
    for key in PARAM_KEYS:
        numeric = numeric_grad(params, x, y, key, eps)
        denom = np.maximum(1e-8, np.abs(numeric) + np.abs(analytic[key]))
        report[key] = float(np.max(np.abs(numeric - analytic[key]) / denom))
    return report
