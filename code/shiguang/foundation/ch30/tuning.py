"""模型调优：TimeSeriesSplit + GridSearchCV / RandomizedSearchCV。"""

from __future__ import annotations

import numpy as np
from scipy.stats import loguniform
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GridSearchCV, RandomizedSearchCV, TimeSeriesSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


def make_logistic_pipeline() -> Pipeline:
    """标准化 + 逻辑回归；预处理放进 Pipeline，CV 每折只在自己的训练段拟合。"""
    return Pipeline(
        [
            ("scaler", StandardScaler()),
            (
                "model",
                LogisticRegression(
                    max_iter=1000,
                    solver="lbfgs",
                ),
            ),
        ]
    )


def time_cv(n_splits: int = 4) -> TimeSeriesSplit:
    """时间序列 CV：训练在前、验证在后，不随机打乱。"""
    return TimeSeriesSplit(n_splits=n_splits)


def grid_search_logistic(
    x_train: np.ndarray,
    y_train: np.ndarray,
    n_splits: int = 4,
) -> GridSearchCV:
    """在 C 与 class_weight 的二维网格上搜索；评分用 ROC-AUC。"""
    param_grid = {
        "model__C": [1e-3, 1e-2, 1e-1, 1.0, 10.0, 100.0],
        "model__class_weight": [None, "balanced"],
    }
    search = GridSearchCV(
        make_logistic_pipeline(),
        param_grid=param_grid,
        scoring="roc_auc",
        cv=time_cv(n_splits=n_splits),
        n_jobs=1,
        refit=True,
    )
    search.fit(x_train, y_train)
    return search


def random_search_logistic(
    x_train: np.ndarray,
    y_train: np.ndarray,
    n_iter: int = 8,
    n_splits: int = 4,
    seed: int = 42,
) -> RandomizedSearchCV:
    """C 从 1e-3–1e2 对数分布采样，class_weight 取 None/balanced。"""
    param_distributions = {
        "model__C": loguniform(1e-3, 1e2),
        "model__class_weight": [None, "balanced"],
    }
    search = RandomizedSearchCV(
        make_logistic_pipeline(),
        param_distributions=param_distributions,
        n_iter=n_iter,
        scoring="roc_auc",
        cv=time_cv(n_splits=n_splits),
        random_state=seed,
        n_jobs=1,
        refit=True,
    )
    search.fit(x_train, y_train)
    return search


def search_summary(search: GridSearchCV | RandomizedSearchCV) -> dict[str, object]:
    """把最佳参数与 CV 均值/标准差收成一行，便于打印和写报告。"""
    best_index = int(search.best_index_)
    return {
        "best_params": dict(search.best_params_),
        "cv_mean": float(search.cv_results_["mean_test_score"][best_index]),
        "cv_std": float(search.cv_results_["std_test_score"][best_index]),
        "best_estimator": search.best_estimator_,
    }
