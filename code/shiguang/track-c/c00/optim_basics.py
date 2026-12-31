"""C0 §3 优化基础：凸性判据、约束小例子、小批量梯度噪声。"""

from __future__ import annotations

import numpy as np


def hessian_eigenvalues(h: np.ndarray) -> np.ndarray:
    h = np.asarray(h, dtype=float)
    return np.linalg.eigvalsh((h + h.T) / 2.0)


def is_convex_2d(h: np.ndarray) -> bool:
    """二阶判据：Hessian 半正定。"""
    return bool(np.all(hessian_eigenvalues(h) >= -1e-12))


def convex_examples() -> list[tuple[str, np.ndarray, bool]]:
    """(名称, Hessian, 是否凸) 的构造例子。"""
    cases = [
        ("f=x²+y²", np.array([[2.0, 0.0], [0.0, 2.0]])),
        ("f=(a-1)²+5(b-2)²", np.array([[2.0, 0.0], [0.0, 10.0]])),
        ("f=x²−y²", np.array([[2.0, 0.0], [0.0, -2.0]])),
        ("f=x⁴−3x², x=0", np.array([[-6.0]])),
        ("f=x⁴−3x², x=1", np.array([[6.0]])),
    ]
    return [(name, h, is_convex_2d(h)) for name, h in cases]


def solve_lagrange_equality() -> dict[str, float]:
    """min x²+y² s.t. x+y=1：解 KKT 线性 system。"""
    a = np.array([[2.0, 0.0, 1.0], [0.0, 2.0, 1.0], [1.0, 1.0, 0.0]])
    rhs = np.array([0.0, 0.0, 1.0])
    x, y, lam = np.linalg.solve(a, rhs)
    return {"x": float(x), "y": float(y), "lam": float(lam), "f": float(x * x + y * y)}


def batch_gradient_stats(
    seed: int = 7, n: int = 2000, batch: int = 16, trials: int = 200, w: float = 0.0
) -> dict[str, float]:
    """y=3x+1，MSE 在 w=0 处的全量/小批量梯度统计。"""
    rng = np.random.default_rng(seed)
    x = rng.standard_normal(n)
    y = 3.0 * x + 1.0
    full = float(np.mean(2.0 * (w * x - y) * x))
    samples = np.empty(trials, dtype=float)
    for t in range(trials):
        idx = rng.choice(n, size=batch, replace=False)
        xb, yb = x[idx], y[idx]
        samples[t] = np.mean(2.0 * (w * xb - yb) * xb)
    return {
        "full_grad": full,
        "batch_mean": float(np.mean(samples)),
        "batch_std": float(np.std(samples, ddof=1)),
        "theoretical_std": float(np.sqrt(76.0 / batch)),
    }
