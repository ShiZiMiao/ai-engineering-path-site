"""C0 §4 信息论与数值稳定：KL、log-sum-exp、softmax 与精度演示。"""

from __future__ import annotations

import numpy as np


def log_sum_exp(z: np.ndarray) -> float:
    """数值稳定的 log(sum(exp(z)))。"""
    z = np.asarray(z, dtype=float)
    m = float(np.max(z))
    return m + float(np.log(np.sum(np.exp(z - m))))


def naive_softmax(z: np.ndarray) -> np.ndarray:
    """朴素 softmax：大 logits 会溢出。"""
    z = np.asarray(z, dtype=float)
    e = np.exp(z)
    return e / np.sum(e)


def stable_softmax(z: np.ndarray) -> np.ndarray:
    """减最大值的 softmax：平移不变，避免上溢。"""
    z = np.asarray(z, dtype=float)
    shifted = z - np.max(z)
    e = np.exp(shifted)
    return e / np.sum(e)


def log_softmax(z: np.ndarray) -> np.ndarray:
    """log(softmax(z)) = z - log-sum-exp(z)。"""
    z = np.asarray(z, dtype=float)
    return z - log_sum_exp(z)


def cross_entropy(p: np.ndarray, q: np.ndarray) -> float:
    """H(p, q) = -sum p * log(q)。"""
    p = np.asarray(p, dtype=float)
    q = np.asarray(q, dtype=float)
    if np.any(q <= 0):
        raise ValueError("q must be positive")
    if not np.isclose(p.sum(), 1.0):
        raise ValueError("p must sum to 1")
    return float(-np.sum(p * np.log(q)))


def kl_divergence(p: np.ndarray, q: np.ndarray) -> float:
    """D_KL(p||q) = sum p * log(p/q)，自然对数（nats）。"""
    p = np.asarray(p, dtype=float)
    q = np.asarray(q, dtype=float)
    if np.any(p < 0) or np.any(q <= 0):
        raise ValueError("p >= 0 and q > 0 required")
    if not np.isclose(p.sum(), 1.0) or not np.isclose(q.sum(), 1.0):
        raise ValueError("p and q must sum to 1")
    mask = p > 0
    return float(np.sum(p[mask] * np.log(p[mask] / q[mask])))


def kl_grad_logits(p: np.ndarray, z: np.ndarray) -> np.ndarray:
    """KL(p || softmax(z)) 对 logits z 的梯度：q - p。"""
    return stable_softmax(z) - np.asarray(p, dtype=float)


def precision_demo() -> dict[str, str]:
    """float16/float32 的溢出与累加误差演示（CPU 教学演示，不是 GPU 实测）。"""
    with np.errstate(over="ignore"):
        exp12 = np.exp(np.float64(12.0))
        exp100 = np.exp(np.float64(100.0))
        float16_exp12 = np.float16(exp12)
        float32_exp100 = np.float32(exp100)
        add16 = np.float16(2048) + np.float16(1)
        add32 = np.float32(1e8) + np.float32(1)
    return {
        "float16_exp12": str(float16_exp12),
        "float32_exp100": str(float32_exp100),
        "float16_2048_add_1": f"{float(add16):.1f}",
        "float32_1e8_add_1": f"{float(add32):.1f}",
    }
