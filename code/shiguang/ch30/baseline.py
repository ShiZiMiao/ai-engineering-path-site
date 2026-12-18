"""第 30 章的规则基线：复用第 29 章的规则分数与价格基线。"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score, roc_auc_score

CONDITION_ORD = {"八成新": 0.0, "九成新": 1.0, "全新": 2.0}


def condition_ord(df: pd.DataFrame) -> np.ndarray:
    """成色有序编码：八成新=0、九成新=1、全新=2。"""
    return df["condition"].map(CONDITION_ORD).fillna(0.0).to_numpy(dtype=float)


def has_box_flag(df: pd.DataFrame) -> np.ndarray:
    """配件：是=1、否=0。"""
    return (df["has_box"] == "是").to_numpy(dtype=float)


def rule_score(df: pd.DataFrame) -> np.ndarray:
    """第 29 章的规则分数；权重是教学规则，不是拟合参数。"""
    usage = df["usage_months"].to_numpy(dtype=float)
    return 0.4 * usage - 8.0 * has_box_flag(df) - 6.0 * condition_ord(df)


def price_baseline(df: pd.DataFrame) -> np.ndarray:
    """回归规则基线：0.85 × 挂牌价。"""
    return 0.85 * df["listed_price"].to_numpy(dtype=float)


def threshold_by_f1(y_true: np.ndarray, score: np.ndarray) -> tuple[float, dict[str, float]]:
    """在验证集上按 F1 选阈值；真实业务应改用代价矩阵。"""
    y = np.asarray(y_true, dtype=int)
    scores = np.asarray(score, dtype=float)
    candidates = np.unique(np.round(scores, 6))
    best_threshold = float(candidates[0])
    best_f1 = -1.0
    for threshold in candidates:
        pred = (scores >= threshold).astype(int)
        value = float(f1_score(y, pred, zero_division=0))
        if value > best_f1:
            best_f1 = value
            best_threshold = float(threshold)
    pred = (scores >= best_threshold).astype(int)
    auc = float("nan")
    if len(np.unique(y)) > 1:
        auc = float(roc_auc_score(y, scores))
    return best_threshold, {
        "accuracy": float(accuracy_score(y, pred)),
        "precision": float(precision_score(y, pred, zero_division=0)),
        "recall": float(recall_score(y, pred, zero_division=0)),
        "f1": float(f1_score(y, pred, zero_division=0)),
        "roc_auc": auc,
    }
