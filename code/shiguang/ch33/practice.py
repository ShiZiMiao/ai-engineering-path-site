"""第 33 章练习骨架：3 个必做 TODO。

TODO 1 = 选择率；TODO 2 = TPR；TODO 3 = FPR。测试默认 skip；
填完一个 TODO，去掉对应测试的 skip 并跑一次。
"""

from __future__ import annotations

import numpy as np


def selection_rate(y_pred: np.ndarray) -> float:
    """TODO 1：正例预测数 / 样本数；空数组返回 nan。"""
    raise NotImplementedError("TODO 1: 实现 selection_rate")


def tpr(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """TODO 2：TP / (TP + FN)；没有真实正例时返回 nan。"""
    raise NotImplementedError("TODO 2: 实现 tpr")


def fpr(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """TODO 3：FP / (FP + TN)；没有真实负例时返回 nan。"""
    raise NotImplementedError("TODO 3: 实现 fpr")
