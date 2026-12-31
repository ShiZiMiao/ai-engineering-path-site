"""分类/回归指标的手写实现；不依赖 scikit-learn。

口径：
- 二分类标签为 0/1，正例为 1；
- Precision/Recall/F1 的分母为 0 时返回 0.0；
- ROC-AUC 用梯形积分；PR-AUC 用 average precision 的阶梯面积；
- MAPE 在实际值为 0 时抛 ValueError。
"""

from __future__ import annotations

import numpy as np


def _as_binary(values: object, name: str) -> np.ndarray:
    arr = np.asarray(values)
    if arr.ndim != 1:
        raise ValueError(f"{name} 必须是一维数组")
    if not np.isin(arr, [0, 1]).all():
        raise ValueError(f"{name} 只能包含 0/1")
    return arr.astype(int)


def _as_float(values: object, name: str) -> np.ndarray:
    arr = np.asarray(values, dtype=float)
    if arr.ndim != 1:
        raise ValueError(f"{name} 必须是一维数组")
    if not np.isfinite(arr).all():
        raise ValueError(f"{name} 含 NaN 或无穷大")
    return arr


def confusion_counts(y_true: object, y_pred: object) -> dict[str, int]:
    """返回 TP/FP/TN/FN 四格计数。"""
    y = _as_binary(y_true, "y_true")
    p = _as_binary(y_pred, "y_pred")
    if len(y) != len(p):
        raise ValueError("y_true 与 y_pred 长度不一致")
    tp = int(np.sum((y == 1) & (p == 1)))
    fp = int(np.sum((y == 0) & (p == 1)))
    tn = int(np.sum((y == 0) & (p == 0)))
    fn = int(np.sum((y == 1) & (p == 0)))
    return {"tp": tp, "fp": fp, "tn": tn, "fn": fn}


def accuracy(y_true: object, y_pred: object) -> float:
    c = confusion_counts(y_true, y_pred)
    total = c["tp"] + c["fp"] + c["tn"] + c["fn"]
    return (c["tp"] + c["tn"]) / total


def precision(y_true: object, y_pred: object) -> float:
    c = confusion_counts(y_true, y_pred)
    denom = c["tp"] + c["fp"]
    return c["tp"] / denom if denom else 0.0


def recall(y_true: object, y_pred: object) -> float:
    c = confusion_counts(y_true, y_pred)
    denom = c["tp"] + c["fn"]
    return c["tp"] / denom if denom else 0.0


def f1(y_true: object, y_pred: object) -> float:
    p = precision(y_true, y_pred)
    r = recall(y_true, y_pred)
    return 2 * p * r / (p + r) if (p + r) else 0.0


def roc_curve(y_true: object, scores: object) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """返回 FPR、TPR 与对应阈值；起点补 (0, 0)。"""
    y = _as_binary(y_true, "y_true")
    s = _as_float(scores, "scores")
    if len(y) != len(s):
        raise ValueError("y_true 与 scores 长度不一致")
    n_pos = int(y.sum())
    n_neg = len(y) - n_pos
    if n_pos == 0 or n_neg == 0:
        raise ValueError("ROC 需要至少一个正例和一个负例")

    order = np.argsort(-s, kind="mergesort")
    y_sorted = y[order]
    s_sorted = s[order]
    distinct = np.where(np.diff(s_sorted))[0]
    idx = np.r_[distinct, len(s_sorted) - 1]
    tps = np.cumsum(y_sorted)[idx]
    fps = 1 + idx - tps
    tpr = tps / n_pos
    fpr = fps / n_neg
    return np.r_[0.0, fpr], np.r_[0.0, tpr], s_sorted[idx]


def auc(fpr: object, tpr: object) -> float:
    """梯形积分；输入是 ROC 曲线上的点。"""
    x = np.asarray(fpr, dtype=float)
    y = np.asarray(tpr, dtype=float)
    if x.ndim != 1 or y.ndim != 1 or len(x) != len(y) or len(x) < 2:
        raise ValueError("fpr/tpr 必须是等长一维数组，且至少 2 个点")
    return float(np.sum((x[1:] - x[:-1]) * (y[1:] + y[:-1]) / 2.0))


def roc_auc_score(y_true: object, scores: object) -> float:
    fpr, tpr, _ = roc_curve(y_true, scores)
    return auc(fpr, tpr)


def precision_recall_curve(
    y_true: object, scores: object
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """返回每个阈值下的 Precision、Recall 与阈值（不含端点）。"""
    y = _as_binary(y_true, "y_true")
    s = _as_float(scores, "scores")
    if len(y) != len(s):
        raise ValueError("y_true 与 scores 长度不一致")
    n_pos = int(y.sum())
    if n_pos == 0:
        raise ValueError("PR 曲线需要至少一个正例")

    order = np.argsort(-s, kind="mergesort")
    y_sorted = y[order]
    s_sorted = s[order]
    distinct = np.where(np.diff(s_sorted))[0]
    idx = np.r_[distinct, len(s_sorted) - 1]
    tps = np.cumsum(y_sorted)[idx]
    fps = 1 + idx - tps
    precision_values = tps / (tps + fps)
    recall_values = tps / n_pos
    return precision_values, recall_values, s_sorted[idx]


def average_precision(y_true: object, scores: object) -> float:
    """PR-AUC 的阶梯面积：每个不同阈值处 (Recall 增量 × Precision)。"""
    y = _as_binary(y_true, "y_true")
    s = _as_float(scores, "scores")
    if len(y) != len(s):
        raise ValueError("y_true 与 scores 长度不一致")
    n_pos = int(y.sum())
    if n_pos == 0:
        raise ValueError("average_precision 需要至少一个正例")

    order = np.argsort(-s, kind="mergesort")
    y_sorted = y[order]
    s_sorted = s[order]
    tp = 0
    fp = 0
    prev_recall = 0.0
    ap = 0.0
    for i in range(len(y_sorted)):
        if y_sorted[i] == 1:
            tp += 1
        else:
            fp += 1
        at_change = i == len(y_sorted) - 1 or s_sorted[i] != s_sorted[i + 1]
        if at_change:
            recall_value = tp / n_pos
            precision_value = tp / (tp + fp)
            ap += (recall_value - prev_recall) * precision_value
            prev_recall = recall_value
    return float(ap)


def mae(y_true: object, y_pred: object) -> float:
    y = _as_float(y_true, "y_true")
    p = _as_float(y_pred, "y_pred")
    if len(y) != len(p):
        raise ValueError("y_true 与 y_pred 长度不一致")
    return float(np.mean(np.abs(y - p)))


def mse(y_true: object, y_pred: object) -> float:
    y = _as_float(y_true, "y_true")
    p = _as_float(y_pred, "y_pred")
    if len(y) != len(p):
        raise ValueError("y_true 与 y_pred 长度不一致")
    return float(np.mean((y - p) ** 2))


def rmse(y_true: object, y_pred: object) -> float:
    return float(np.sqrt(mse(y_true, y_pred)))


def r2(y_true: object, y_pred: object) -> float:
    y = _as_float(y_true, "y_true")
    p = _as_float(y_pred, "y_pred")
    if len(y) != len(p):
        raise ValueError("y_true 与 y_pred 长度不一致")
    ss_res = float(np.sum((y - p) ** 2))
    ss_tot = float(np.sum((y - np.mean(y)) ** 2))
    if np.isclose(ss_tot, 0.0):
        raise ValueError("y_true 为常数时 R² 无定义")
    return 1.0 - ss_res / ss_tot


def mape(y_true: object, y_pred: object) -> float:
    """平均绝对百分比误差；实际值为 0 时无定义。"""
    y = _as_float(y_true, "y_true")
    p = _as_float(y_pred, "y_pred")
    if len(y) != len(p):
        raise ValueError("y_true 与 y_pred 长度不一致")
    if np.any(y == 0):
        raise ValueError("MAPE 在实际值为 0 时无定义")
    return float(np.mean(np.abs((y - p) / y)) * 100.0)


def brier_score(y_true: object, probs: object) -> float:
    y = _as_binary(y_true, "y_true")
    p = _as_float(probs, "probs")
    if len(y) != len(p):
        raise ValueError("y_true 与 probs 长度不一致")
    if np.any((p < 0) | (p > 1)):
        raise ValueError("probs 必须在 [0, 1]")
    return float(np.mean((p - y) ** 2))


def reliability_curve(
    y_true: object, probs: object, n_bins: int = 10
) -> list[tuple[float, float, int]]:
    """返回 (平均预测概率, 实际正例率, 样本数)，跳过空箱。"""
    y = _as_binary(y_true, "y_true")
    p = _as_float(probs, "probs")
    if len(y) != len(p):
        raise ValueError("y_true 与 probs 长度不一致")
    if np.any((p < 0) | (p > 1)):
        raise ValueError("probs 必须在 [0, 1]")
    if n_bins < 2:
        raise ValueError("n_bins 至少为 2")

    edges = np.linspace(0.0, 1.0, n_bins + 1)
    bin_ids = np.clip(np.digitize(p, edges[1:-1]), 0, n_bins - 1)
    out: list[tuple[float, float, int]] = []
    for b in range(n_bins):
        mask = bin_ids == b
        if mask.any():
            out.append((float(p[mask].mean()), float(y[mask].mean()), int(mask.sum())))
    return out
