"""第 31 章统一指标口径：回归 MAE/RMSE/R²，分类 P/R/F1/ROC-AUC。"""

from __future__ import annotations

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    mean_absolute_error,
    mean_squared_error,
    precision_score,
    r2_score,
    recall_score,
    roc_auc_score,
)


def regression_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    """与第 29/30 章同一口径；RMSE 由 MSE 开根。"""
    y = np.asarray(y_true, dtype=float)
    pred = np.asarray(y_pred, dtype=float)
    mse = float(mean_squared_error(y, pred))
    return {
        "mae": float(mean_absolute_error(y, pred)),
        "rmse": float(np.sqrt(mse)),
        "r2": float(r2_score(y, pred)),
    }


def classification_metrics(
    y_true: np.ndarray,
    score: np.ndarray,
    threshold: float = 0.5,
) -> dict[str, float]:
    """score 是概率或连续分数；阈值只影响 P/R/F1，不影响 AUC。"""
    y = np.asarray(y_true, dtype=int)
    values = np.asarray(score, dtype=float)
    pred = (values >= threshold).astype(int)
    auc = float("nan")
    if len(np.unique(y)) > 1:
        auc = float(roc_auc_score(y, values))
    return {
        "accuracy": float(accuracy_score(y, pred)),
        "precision": float(precision_score(y, pred, zero_division=0)),
        "recall": float(recall_score(y, pred, zero_division=0)),
        "f1": float(f1_score(y, pred, zero_division=0)),
        "roc_auc": auc,
    }
