"""C13 统计小工具：softmax、交叉熵、余弦与准确率（只用标准库）。

口径：
- softmax 带数值稳定（先减最大值）；
- cross_entropy 用概率分布计算 −Σ p log q，q 取 max(q, eps)；
- cosine 截断到 [−1, 1]，零向量返回 0；
- accuracy 取 argmax 与标签一致的样本占比。
"""

from __future__ import annotations

import math


def softmax(logits: list[float], temperature: float = 1.0) -> list[float]:
    """数值稳定的 softmax；temperature 必须为正。"""
    if not logits:
        raise ValueError("softmax requires non-empty logits")
    if isinstance(temperature, bool) or not isinstance(temperature, (int, float)) or temperature <= 0:
        raise ValueError("temperature must be a positive number")
    scaled = [float(z) / float(temperature) for z in logits]
    top = max(scaled)
    exps = [math.exp(z - top) for z in scaled]
    total = sum(exps)
    return [e / total for e in exps]


def log_softmax(logits: list[float]) -> list[float]:
    """数值稳定的 log-softmax（无温度）。"""
    if not logits:
        raise ValueError("log_softmax requires non-empty logits")
    top = max(float(z) for z in logits)
    shifted = [float(z) - top for z in logits]
    log_sum = math.log(sum(math.exp(z) for z in shifted))
    return [z - log_sum for z in shifted]


def cross_entropy(target_probs: list[float], pred_probs: list[float], eps: float = 1e-12) -> float:
    """交叉熵 −Σ p log q；两分布长度必须一致且都已归一化。"""
    if len(target_probs) != len(pred_probs) or not target_probs:
        raise ValueError("target and prediction distributions must have same non-zero length")
    total = 0.0
    for p, q in zip(target_probs, pred_probs):
        if p > 0.0:
            total -= float(p) * math.log(max(float(q), eps))
    return total


def cosine(a: list[float], b: list[float]) -> float:
    """余弦相似度；长度不同抛 ValueError，零向量返回 0。"""
    if len(a) != len(b) or not a:
        raise ValueError("cosine requires same non-empty length")
    na = math.sqrt(sum(float(x) * float(x) for x in a))
    nb = math.sqrt(sum(float(x) * float(x) for x in b))
    if na == 0.0 or nb == 0.0:
        return 0.0
    dot = sum(float(x) * float(y) for x, y in zip(a, b))
    return max(-1.0, min(1.0, dot / (na * nb)))


def argmax(values: list[float]) -> int:
    """返回最大值的第一个下标；空列表抛 ValueError。"""
    if not values:
        raise ValueError("argmax requires non-empty values")
    best = 0
    for i in range(1, len(values)):
        if values[i] > values[best]:
            best = i
    return best


def accuracy(rows: list[list[float]], labels: list[int]) -> float:
    """按 argmax 准确率；行数与标签数不一致抛 ValueError。"""
    if not rows or len(rows) != len(labels):
        raise ValueError("accuracy requires matching non-empty rows and labels")
    hits = sum(1 for row, y in zip(rows, labels) if argmax(row) == y)
    return hits / len(rows)


def mean(values: list[float]) -> float:
    """算术平均；空列表抛 ValueError。"""
    if not values:
        raise ValueError("mean requires non-empty values")
    return sum(float(v) for v in values) / len(values)
