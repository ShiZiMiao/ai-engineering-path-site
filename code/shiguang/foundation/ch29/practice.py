"""第 29 章练习骨架：6 个必做 TODO + 3 个 L3 TODO。

测试默认 skip；填完一个 TODO，去掉对应测试的 skip 并跑一次。
"""

from __future__ import annotations

import numpy as np


def confusion_counts(y_true: object, y_pred: object) -> dict[str, int]:
    """TODO 1：返回 TP/FP/TN/FN 四格计数。"""
    raise NotImplementedError("TODO 1: 实现混淆矩阵四格")


def precision_recall_f1(y_true: object, y_pred: object) -> tuple[float, float, float]:
    """TODO 2：返回 Precision/Recall/F1；分母为 0 时返回 0.0。"""
    raise NotImplementedError("TODO 2: 实现 P/R/F1")


def roc_points(y_true: object, scores: object) -> tuple[np.ndarray, np.ndarray]:
    """TODO 3：返回 ROC 曲线的 FPR/TPR；起点补 (0, 0)。"""
    raise NotImplementedError("TODO 3: 实现 ROC 点")


def regression_metrics(y_true: object, y_pred: object) -> dict[str, float]:
    """TODO 4：返回 mae/mse/rmse/r2/mape；MAPE 遇到 0 抛 ValueError。"""
    raise NotImplementedError("TODO 4: 实现回归指标")


def kfold_indices(n: int, k: int = 5, seed: int = 42) -> list[tuple[np.ndarray, np.ndarray]]:
    """TODO 5：返回 K 折的 (train_idx, val_idx)，折间不重叠。"""
    raise NotImplementedError("TODO 5: 实现 K 折")


def threshold_by_cost(
    y_true: object, scores: object, cost_fn: float = 10.0, cost_fp: float = 1.0
) -> dict[str, float | int]:
    """TODO 6：按期望代价选阈值；返回 threshold/cost 与四格。"""
    raise NotImplementedError("TODO 6: 实现代价最优阈值")


def reliability_curve(
    y_true: object, probs: object, n_bins: int = 10
) -> list[tuple[float, float, int]]:
    """L3 TODO 7：返回 (平均预测概率, 实际正例率, 样本数)，跳过空箱。"""
    raise NotImplementedError("L3 TODO 7: 实现可靠性图")


def bootstrap_ci(
    values: object, metric_fn, n_boot: int = 1000, alpha: float = 0.05, seed: int = 42
) -> tuple[float, float]:
    """L3 TODO 8：对样本重采样，返回指标的 (alpha/2, 1-alpha/2) 区间。"""
    raise NotImplementedError("L3 TODO 8: 实现 bootstrap 区间")


def macro_micro_scores(y_true: object, y_pred: object) -> dict[str, float]:
    """L3 TODO 9：返回 macro_precision/macro_recall/macro_f1 与 micro_*。"""
    raise NotImplementedError("L3 TODO 9: 实现 macro/micro 指标")
