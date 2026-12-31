"""第 34 章练习骨架：3 个必做 TODO。

TODO 1 = MAPE；TODO 2 = 容量约束 Recall；TODO 3 = 低价规则。
测试默认 skip；填完一个，去掉对应测试的 skip 并跑一次。
"""

from __future__ import annotations

import numpy as np


def mape(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """TODO 1：平均绝对百分比误差（%）；真实值为 0 的样本跳过。"""
    raise NotImplementedError("TODO 1: 实现 mape")


def recall_at_capacity(y_true: np.ndarray, scores: np.ndarray, capacity: int) -> float:
    """TODO 2：按分数取前 capacity 条，TP / 真实正例数。"""
    raise NotImplementedError("TODO 2: 实现 recall_at_capacity")


def low_price_flag(listed_price: float, reference_price: float, cutoff: float = 0.70) -> int:
    """TODO 3：挂牌价低于参考价的 `cutoff` 倍时返回 1，否则 0。"""
    raise NotImplementedError("TODO 3: 实现 low_price_flag")
