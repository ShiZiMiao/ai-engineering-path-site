"""sklearn 对照：LinearRegression / LogisticRegression / Pipeline 与指标口径。"""

from __future__ import annotations

import numpy as np
from sklearn.linear_model import LinearRegression, LogisticRegression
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
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


def fit_linear_sklearn(x_train: np.ndarray, y_train: np.ndarray) -> LinearRegression:
    """原始特征 + 截距；系数可直接按“元/单位”解释。"""
    model = LinearRegression()
    model.fit(x_train, y_train)
    return model


def fit_logistic_sklearn(
    x_train: np.ndarray,
    y_train: np.ndarray,
    c_value: float = 1e6,
) -> Pipeline:
    """标准化 + 逻辑回归；C 取大值近似关闭正则化，便于与从零实现对照。"""
    model = Pipeline(
        [
            ("scaler", StandardScaler()),
            (
                "model",
                LogisticRegression(
                    C=c_value,
                    max_iter=1000,
                    solver="lbfgs",
                ),
            ),
        ]
    )
    model.fit(x_train, y_train)
    return model


def regression_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    """MAE / RMSE / R²；单位分别是元、元、无量纲。"""
    mae = float(mean_absolute_error(y_true, y_pred))
    mse = float(mean_squared_error(y_true, y_pred))
    return {
        "mae": mae,
        "rmse": float(np.sqrt(mse)),
        "r2": float(r2_score(y_true, y_pred)),
    }


def classification_metrics(
    y_true: np.ndarray,
    proba: np.ndarray,
    threshold: float = 0.5,
) -> dict[str, float]:
    """Accuracy / Precision / Recall / F1 / ROC-AUC；阈值默认 0.5。"""
    pred = (np.asarray(proba) >= threshold).astype(int)
    y = np.asarray(y_true, dtype=int)
    auc = float("nan")
    if len(np.unique(y)) > 1:
        auc = float(roc_auc_score(y, proba))
    return {
        "accuracy": float(accuracy_score(y, pred)),
        "precision": float(precision_score(y, pred, zero_division=0)),
        "recall": float(recall_score(y, pred, zero_division=0)),
        "f1": float(f1_score(y, pred, zero_division=0)),
        "roc_auc": auc,
    }


def linear_coefficients(
    model: LinearRegression,
    feature_names: list[str],
) -> list[tuple[str, float]]:
    """把 sklearn 线性回归的系数与特征名配对，按绝对值从大到小排。"""
    pairs = list(zip(feature_names, model.coef_.tolist(), strict=True))
    return sorted(pairs, key=lambda item: abs(item[1]), reverse=True)


def logistic_coefficients(
    model: Pipeline,
    feature_names: list[str],
) -> list[tuple[str, float]]:
    """Pipeline 内逻辑回归的系数在标准化尺度上；只比较符号/相对大小。"""
    coef = model.named_steps["model"].coef_[0]
    pairs = list(zip(feature_names, coef.tolist(), strict=True))
    return sorted(pairs, key=lambda item: abs(item[1]), reverse=True)
