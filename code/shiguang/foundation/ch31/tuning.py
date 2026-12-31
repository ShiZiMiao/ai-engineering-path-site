"""第 31 章最小调参：TimeSeriesSplit + Grid/Random Search。

只调复杂度参数，不碰 test；与第 30 章 tuning.py 同一 CV 口径。
"""

from __future__ import annotations

import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.model_selection import GridSearchCV, RandomizedSearchCV, TimeSeriesSplit
from sklearn.tree import DecisionTreeRegressor

RANDOM_STATE = 31


def time_cv(n_splits: int = 4) -> TimeSeriesSplit:
    """训练在前、验证在后；不随机打乱，避免时间泄漏。"""
    return TimeSeriesSplit(n_splits=n_splits)


def tune_tree(x_train: np.ndarray, y_train: np.ndarray) -> GridSearchCV:
    """单树：深度 × 最小叶样本数。"""
    search = GridSearchCV(
        DecisionTreeRegressor(random_state=RANDOM_STATE),
        param_grid={
            "max_depth": [2, 3, 4, 5],
            "min_samples_leaf": [1, 4, 8, 16],
        },
        scoring="neg_mean_absolute_error",
        cv=time_cv(),
        n_jobs=1,
        refit=True,
    )
    return search.fit(x_train, y_train)


def tune_forest(x_train: np.ndarray, y_train: np.ndarray) -> RandomizedSearchCV:
    """森林：树数 × 特征比例 × 叶大小；固定预算抽样。"""
    search = RandomizedSearchCV(
        RandomForestRegressor(random_state=RANDOM_STATE, n_jobs=1),
        param_distributions={
            "n_estimators": [100, 200, 300],
            "max_features": [0.5, 0.7, 1.0],
            "min_samples_leaf": [1, 3, 8],
        },
        n_iter=6,
        scoring="neg_mean_absolute_error",
        cv=time_cv(),
        n_jobs=1,
        refit=True,
        random_state=RANDOM_STATE,
    )
    return search.fit(x_train, y_train)


def tune_hist(x_train: np.ndarray, y_train: np.ndarray) -> GridSearchCV:
    """GBDT：学习率 × 最大叶数；max_iter 固定，避免把早停混进搜索。"""
    search = GridSearchCV(
        HistGradientBoostingRegressor(
            max_iter=200,
            early_stopping=False,
            random_state=RANDOM_STATE,
        ),
        param_grid={
            "learning_rate": [0.03, 0.05, 0.1],
            "max_leaf_nodes": [7, 15, 31],
        },
        scoring="neg_mean_absolute_error",
        cv=time_cv(),
        n_jobs=1,
        refit=True,
    )
    return search.fit(x_train, y_train)


def search_summary(search: GridSearchCV | RandomizedSearchCV) -> dict[str, object]:
    """返回最佳参数与 CV MAE 均值/标准差；分数是负 MAE，这里翻正。"""
    index = int(search.best_index_)
    results = search.cv_results_
    return {
        "best_params": search.best_params_,
        "cv_mae_mean": -float(results["mean_test_score"][index]),
        "cv_mae_std": float(results["std_test_score"][index]),
    }
