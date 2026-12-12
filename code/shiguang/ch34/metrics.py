"""P1 立项用的最小指标集：回归误差、分类 P/R/F1、容量约束 Recall 与 AP。

公式与读法回链第 29 章；本章只把它们接到 P1 的两个任务上，不重新教指标。
"""

from __future__ import annotations

import math

import numpy as np


def _pairs(y_true, y_pred) -> tuple[np.ndarray, np.ndarray]:
    y = np.asarray(y_true, dtype=float)
    p = np.asarray(y_pred, dtype=float)
    if y.shape != p.shape:
        raise ValueError("y_true 与 y_pred 形状不一致")
    return y, p


def mae(y_true, y_pred) -> float:
    y, p = _pairs(y_true, y_pred)
    return float(np.mean(np.abs(y - p))) if len(y) else float("nan")


def rmse(y_true, y_pred) -> float:
    y, p = _pairs(y_true, y_pred)
    return float(math.sqrt(np.mean((y - p) ** 2))) if len(y) else float("nan")


def mape(y_true, y_pred) -> float:
    """平均绝对百分比误差，单位 %；真实值为 0 的样本跳过。"""
    y, p = _pairs(y_true, y_pred)
    mask = y != 0
    if not mask.any():
        return float("nan")
    return float(np.mean(np.abs((y[mask] - p[mask]) / y[mask])) * 100.0)


def p95_abs_error(y_true, y_pred) -> float:
    y, p = _pairs(y_true, y_pred)
    return float(np.percentile(np.abs(y - p), 95)) if len(y) else float("nan")


def confusion_counts(y_true, y_pred) -> tuple[int, int, int, int]:
    """返回 (TP, FP, TN, FN)。"""
    y = np.asarray(y_true, dtype=int)
    p = np.asarray(y_pred, dtype=int)
    tp = int(((y == 1) & (p == 1)).sum())
    fp = int(((y == 0) & (p == 1)).sum())
    tn = int(((y == 0) & (p == 0)).sum())
    fn = int(((y == 1) & (p == 0)).sum())
    return tp, fp, tn, fn


def _div(num: float, den: float) -> float:
    return float(num) / float(den) if den else float("nan")


def precision(y_true, y_pred) -> float:
    tp, fp, _tn, _fn = confusion_counts(y_true, y_pred)
    return _div(tp, tp + fp)


def recall(y_true, y_pred) -> float:
    tp, _fp, _tn, fn = confusion_counts(y_true, y_pred)
    return _div(tp, tp + fn)


def f1(y_true, y_pred) -> float:
    p = precision(y_true, y_pred)
    r = recall(y_true, y_pred)
    return _div(2 * p * r, p + r) if not math.isnan(p) and not math.isnan(r) else float("nan")


def recall_at_capacity(y_true, scores, capacity: int) -> dict[str, float | int]:
    """按分数取前 `capacity` 条，返回召回/精确/误报数。

    P1 的复核容量由运营定，不由 0.5 阈值定；这就是 T2 的主指标口径。
    """
    y = np.asarray(y_true, dtype=int)
    s = np.asarray(scores, dtype=float)
    if len(y) != len(s):
        raise ValueError("y_true 与 scores 长度不一致")
    capacity = max(0, min(int(capacity), len(y)))
    if capacity == 0:
        return {
            "capacity": 0,
            "tp": 0,
            "fp": 0,
            "recall": float("nan"),
            "precision": float("nan"),
            "base_rate": float("nan"),
        }
    order = np.argsort(-s, kind="stable")[:capacity]
    tp = int(y[order].sum())
    fp = capacity - tp
    positives = int(y.sum())
    return {
        "capacity": capacity,
        "tp": tp,
        "fp": fp,
        "recall": _div(tp, positives),
        "precision": _div(tp, capacity),
        "base_rate": _div(positives, len(y)),
    }


def average_precision(y_true, scores) -> float:
    """PR 曲线下的阶梯面积；与 sklearn 的 average_precision_score 同口径。"""
    y = np.asarray(y_true, dtype=int)
    s = np.asarray(scores, dtype=float)
    if len(y) != len(s):
        raise ValueError("y_true 与 scores 长度不一致")
    positives = int(y.sum())
    if positives == 0:
        return float("nan")
    order = np.argsort(-s, kind="stable")
    y = y[order]
    s = s[order]
    tp = 0
    fp = 0
    previous_recall = 0.0
    area = 0.0
    i = 0
    while i < len(y):
        j = i
        while j + 1 < len(y) and s[j + 1] == s[i]:
            j += 1
        tp += int(y[i : j + 1].sum())
        fp += int((1 - y[i : j + 1]).sum())
        current_recall = tp / positives
        current_precision = tp / (tp + fp) if tp + fp else 0.0
        area += (current_recall - previous_recall) * current_precision
        previous_recall = current_recall
        i = j + 1
    return float(area)
