"""P1 模型工厂：固定超参、固定 seed；本章不重讲模型原理，也不在 test 上调参。"""

from __future__ import annotations

from typing import Protocol

import numpy as np
from sklearn.ensemble import (
    HistGradientBoostingClassifier,
    HistGradientBoostingRegressor,
    RandomForestClassifier,
    RandomForestRegressor,
)
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

SEED = 2035


class RegressorLike(Protocol):
    def fit(self, x, y): ...

    def predict(self, x): ...


class ClassifierLike(Protocol):
    def fit(self, x, y): ...

    def predict_proba(self, x): ...


def make_price_models() -> dict[str, RegressorLike]:
    """T1 的三个模型族；超参固定，调参回链第 30 章。"""
    return {
        "linear": Pipeline(
            [
                ("scale", StandardScaler()),
                ("model", LinearRegression()),
            ]
        ),
        "forest": RandomForestRegressor(
            n_estimators=300,
            min_samples_leaf=5,
            random_state=SEED,
            n_jobs=1,
        ),
        "hist": HistGradientBoostingRegressor(
            max_iter=300,
            learning_rate=0.05,
            max_leaf_nodes=31,
            random_state=SEED,
        ),
    }


def make_risk_models() -> dict[str, ClassifierLike]:
    """T2 的三个模型族；正例约 5%，逻辑回归用 balanced 权重。"""
    return {
        "logistic": Pipeline(
            [
                ("scale", StandardScaler()),
                (
                    "model",
                    LogisticRegression(
                        class_weight="balanced",
                        max_iter=2_000,
                        random_state=SEED,
                    ),
                ),
            ]
        ),
        "forest": RandomForestClassifier(
            n_estimators=300,
            min_samples_leaf=5,
            class_weight="balanced_subsample",
            random_state=SEED,
            n_jobs=1,
        ),
        "hist": HistGradientBoostingClassifier(
            max_iter=300,
            learning_rate=0.05,
            max_leaf_nodes=31,
            random_state=SEED,
        ),
    }


def fit_model(model, x: np.ndarray, y: np.ndarray):
    model.fit(x, y)
    return model


def predict_price(model, x: np.ndarray) -> np.ndarray:
    """回归预测截到非负；参考价输出不应为负。"""
    return np.clip(np.asarray(model.predict(x), dtype=float), 0.0, None)


def predict_score(model, x: np.ndarray) -> np.ndarray:
    """分类器统一输出正例概率；回归器直接输出预测值。"""
    if hasattr(model, "predict_proba"):
        return np.asarray(model.predict_proba(x)[:, 1], dtype=float)
    return np.asarray(model.predict(x), dtype=float)


MODEL_NAMES = {
    "linear": "线性回归",
    "forest": "随机森林",
    "hist": "HistGBM",
    "logistic": "逻辑回归",
}
