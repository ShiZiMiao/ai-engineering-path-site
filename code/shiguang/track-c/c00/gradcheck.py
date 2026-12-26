"""C0 §1 数值梯度：中心差分与解析梯度对照。"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np


def numerical_gradient(
    f: Callable[[np.ndarray], float], x: np.ndarray, h: float = 1e-5
) -> np.ndarray:
    """对每个分量做中心差分 (f(x+h e_i) - f(x-h e_i)) / (2h)。"""
    x = np.asarray(x, dtype=float)
    grad = np.zeros_like(x)
    for i in range(x.size):
        step = np.zeros_like(x)
        step.flat[i] = h
        grad.flat[i] = (f(x + step) - f(x - step)) / (2.0 * h)
    return grad


def max_abs_error(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.max(np.abs(np.asarray(a, dtype=float) - np.asarray(b, dtype=float))))


def gradient_report(
    f: Callable[[np.ndarray], float],
    x: np.ndarray,
    analytic: np.ndarray,
    h: float = 1e-5,
) -> dict[str, object]:
    numeric = numerical_gradient(f, x, h=h)
    return {
        "analytic": np.asarray(analytic, dtype=float),
        "numeric": numeric,
        "max_error": max_abs_error(analytic, numeric),
        "h": h,
    }
