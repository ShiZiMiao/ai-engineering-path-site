"""C0 §1 矩阵微积分：线性层、softmax 交叉熵与解析梯度。"""

from __future__ import annotations

import numpy as np

from info_numeric import log_sum_exp, stable_softmax

# §1 的固定构造例子
W_DEMO = np.array([[1.0, 2.0], [3.0, 4.0]])
X_DEMO = np.array([0.5, -1.0])
B_DEMO = np.array([0.1, 0.2])

MSE_W = np.array([0.5, -0.5])
MSE_X = np.array([1.0, 2.0])
MSE_B = 0.1
MSE_Y = 1.0

QUADRATIC_2D_HESSIAN = np.array([[2.0, 0.0], [0.0, 10.0]])


def linear_forward(w: np.ndarray, x: np.ndarray, b: np.ndarray) -> np.ndarray:
    """线性层 z = Wx + b。"""
    return np.asarray(w, dtype=float) @ np.asarray(x, dtype=float) + np.asarray(b, dtype=float)


def linear_backward(
    w: np.ndarray, x: np.ndarray, grad_z: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """给定上游梯度 g = dL/dz，返回 (dL/dx, dL/dW, dL/db)。"""
    w = np.asarray(w, dtype=float)
    x = np.asarray(x, dtype=float)
    grad_z = np.asarray(grad_z, dtype=float)
    grad_x = w.T @ grad_z
    grad_w = np.outer(grad_z, x)
    grad_b = grad_z.copy()
    return grad_x, grad_w, grad_b


def cross_entropy_from_logits(z: np.ndarray, y_idx: int) -> float:
    """单标签交叉熵 L = -log softmax(z)[y_idx] = LSE(z) - z[y_idx]。"""
    z = np.asarray(z, dtype=float)
    return float(log_sum_exp(z) - z[y_idx])


def cross_entropy_grad_logits(z: np.ndarray, y_idx: int) -> np.ndarray:
    """dL/dz = softmax(z) - one_hot(y_idx)。"""
    z = np.asarray(z, dtype=float)
    grad = stable_softmax(z)
    grad[y_idx] -= 1.0
    return grad


def mse_linear_loss_grad(
    w: np.ndarray, x: np.ndarray, bias: float, y: float
) -> tuple[float, np.ndarray, float, float, float]:
    """L = (w.x + b - y)^2；返回 (loss, grad_w, grad_b, y_hat, residual)。"""
    w = np.asarray(w, dtype=float)
    x = np.asarray(x, dtype=float)
    y_hat = float(w @ x + bias)
    residual = y_hat - y
    loss = residual**2
    grad_w = 2.0 * residual * x
    grad_b = 2.0 * residual
    return loss, grad_w, grad_b, y_hat, residual


def quadratic_2d(a: float, b: float) -> float:
    """第 26 章的二维玩具函数 L(a, b) = (a-1)^2 + 5(b-2)^2。"""
    return (a - 1.0) ** 2 + 5.0 * (b - 2.0) ** 2


def quadratic_2d_grad(a: float, b: float) -> np.ndarray:
    return np.array([2.0 * (a - 1.0), 10.0 * (b - 2.0)])
