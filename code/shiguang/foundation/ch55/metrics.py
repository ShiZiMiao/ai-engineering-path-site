"""Small metric helpers used by chapter 19."""

from __future__ import annotations

import numpy as np


def recall_at_k(similarity: np.ndarray, k: int) -> float:
    """Mean recall@k when row i matches column i."""
    if similarity.ndim != 2 or similarity.shape[0] != similarity.shape[1]:
        raise ValueError("similarity must be square")
    order = np.argsort(-similarity, axis=1)
    ranks = np.argmax(order == np.arange(similarity.shape[0])[:, None], axis=1)
    return float(np.mean(ranks < k))


def accuracy(pred: list[str], true: list[str]) -> float:
    if len(pred) != len(true) or not true:
        raise ValueError("pred and true must have the same non-zero length")
    return float(np.mean([p == t for p, t in zip(pred, true)]))


def confusion(pred: list[str], true: list[str], labels: list[str]) -> np.ndarray:
    """Rows are true labels, columns are predicted labels."""
    index = {label: i for i, label in enumerate(labels)}
    matrix = np.zeros((len(labels), len(labels)), dtype=int)
    for p, t in zip(pred, true):
        matrix[index[t], index[p]] += 1
    return matrix


def exact_match(pred: list[str], true: list[str]) -> float:
    return accuracy(pred, true)


def summary_range(values: list[float]) -> dict[str, float]:
    arr = np.asarray(values, dtype=float)
    return {"mean": float(arr.mean()), "min": float(arr.min()), "max": float(arr.max())}
