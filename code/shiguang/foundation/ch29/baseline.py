"""规则基线与阈值代价：不训练模型，只用业务规则打分。"""

from __future__ import annotations

import numpy as np
import pandas as pd
from metrics import confusion_counts

CONDITION_ORD = {"八成新": 0.0, "九成新": 1.0, "全新": 2.0}
HAS_BOX = {"是": 1.0, "否": 0.0}


def rule_score(df: pd.DataFrame) -> np.ndarray:
    """分类规则分数：越高越可能“大幅降价成交”。

    score = 0.4 * usage_months - 8 * has_box - 6 * condition_ord
    权重是教学规则，不是拟合参数。
    """
    usage = df["usage_months"].to_numpy(dtype=float)
    has_box = df["has_box"].map(HAS_BOX).to_numpy(dtype=float)
    condition = df["condition"].map(CONDITION_ORD).to_numpy(dtype=float)
    if np.isnan(has_box).any() or np.isnan(condition).any():
        raise ValueError("has_box/condition 含未映射值")
    return 0.4 * usage - 8.0 * has_box - 6.0 * condition


def price_baseline(df: pd.DataFrame) -> np.ndarray:
    """回归规则基线：成交价约等于挂牌价的 85%。"""
    return 0.85 * df["listed_price"].to_numpy(dtype=float)


def mean_baseline(y_train: object, n: int) -> np.ndarray:
    """均值基线：对每个样本都预测训练集均值。"""
    return np.full(n, float(np.mean(np.asarray(y_train, dtype=float))))


def expected_cost(
    y_true: object,
    y_pred: object,
    cost_fn: float = 10.0,
    cost_fp: float = 1.0,
) -> float:
    """单样本期望代价 = (FN × C_FN + FP × C_FP) / N。"""
    c = confusion_counts(y_true, y_pred)
    total = c["tp"] + c["fp"] + c["tn"] + c["fn"]
    return (c["fn"] * cost_fn + c["fp"] * cost_fp) / total


def threshold_by_cost(
    y_true: object,
    scores: object,
    cost_fn: float = 10.0,
    cost_fp: float = 1.0,
) -> dict[str, float | int]:
    """在候选阈值中选期望代价最小者；代价相同选更高阈值。"""
    y = np.asarray(y_true, dtype=int)
    s = np.asarray(scores, dtype=float)
    if len(y) != len(s):
        raise ValueError("y_true 与 scores 长度不一致")
    if not np.isin(y, [0, 1]).all():
        raise ValueError("y_true 只能包含 0/1")

    candidates = np.unique(s)
    candidates = np.r_[candidates, candidates.max() + 1.0]
    best: dict[str, float | int] | None = None
    for threshold in candidates:
        pred = (s >= threshold).astype(int)
        cost = expected_cost(y, pred, cost_fn=cost_fn, cost_fp=cost_fp)
        c = confusion_counts(y, pred)
        row: dict[str, float | int] = {
            "threshold": float(threshold),
            "cost": float(cost),
            **c,
        }
        if best is None:
            best = row
        else:
            best_key = (float(best["cost"]), -float(best["threshold"]))
            row_key = (float(row["cost"]), -float(row["threshold"]))
            if row_key < best_key:
                best = row
    assert best is not None
    return best


def threshold_by_accuracy(y_true: object, scores: object) -> dict[str, float | int]:
    """对照用：在候选阈值中选 Accuracy 最高者；代价相同选更高阈值。"""
    y = np.asarray(y_true, dtype=int)
    s = np.asarray(scores, dtype=float)
    candidates = np.unique(s)
    candidates = np.r_[candidates, candidates.max() + 1.0]
    best: dict[str, float | int] | None = None
    for threshold in candidates:
        pred = (s >= threshold).astype(int)
        c = confusion_counts(y, pred)
        total = c["tp"] + c["fp"] + c["tn"] + c["fn"]
        acc = (c["tp"] + c["tn"]) / total
        row: dict[str, float | int] = {
            "threshold": float(threshold),
            "accuracy": float(acc),
            **c,
        }
        if best is None:
            best = row
        else:
            best_key = (-float(best["accuracy"]), -float(best["threshold"]))
            row_key = (-float(row["accuracy"]), -float(row["threshold"]))
            if row_key < best_key:
                best = row
    assert best is not None
    return best
