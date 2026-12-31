"""第 24 章 L3：熵、交叉熵与 KL 的 Bernoulli 例子。"""

from __future__ import annotations

import math

import numpy as np


def _distribution(probs, name: str) -> np.ndarray:
    values = np.asarray(probs, dtype=np.float64)
    if values.ndim != 1 or values.size == 0:
        raise ValueError(f"{name} must be a non-empty 1D array")
    if np.any(values < 0.0):
        raise ValueError(f"{name} must be non-negative")
    if not np.isclose(float(values.sum()), 1.0):
        raise ValueError(f"{name} must sum to 1")
    return values


def _log(value: float, base: float) -> float:
    if base == 2.0:
        return math.log2(value)
    if base == math.e:
        return math.log(value)
    return math.log(value) / math.log(base)


def entropy(probs, base: float = 2.0) -> float:
    """H(p) = -sum p_i log p_i；0 log 0 按 0 处理。"""
    values = _distribution(probs, "probs")
    return float(-sum(p * _log(float(p), base) for p in values if p > 0.0))


def cross_entropy(probs, model, base: float = 2.0) -> float:
    """H(p,q) = -sum p_i log q_i；p_i>0 而 q_i=0 时无定义。"""
    target = _distribution(probs, "probs")
    predicted = _distribution(model, "model")
    if target.shape != predicted.shape:
        raise ValueError("probs and model must have the same shape")
    if np.any((target > 0.0) & (predicted == 0.0)):
        raise ValueError("model has zero probability where probs is positive")
    return float(-sum(p * _log(float(q), base) for p, q in zip(target, predicted) if p > 0.0))


def kl_divergence(probs, model, base: float = 2.0) -> float:
    """D_KL(p||q)=H(p,q)-H(p)；不对称，不是距离。"""
    return cross_entropy(probs, model, base=base) - entropy(probs, base=base)
