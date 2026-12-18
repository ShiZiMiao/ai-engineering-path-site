"""第 31 章随机森林：Bagging + 特征随机，回归/分类同构。"""

from __future__ import annotations

import numpy as np
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor

RANDOM_STATE = 31


def fit_forest_regressor(
    x_train: np.ndarray,
    y_train: np.ndarray,
    n_estimators: int = 300,
    max_features: float | str = 0.7,
    min_samples_leaf: int = 3,
    random_state: int = RANDOM_STATE,
) -> RandomForestRegressor:
    """回归森林：默认 300 棵、每次分裂看 70% 特征。"""
    model = RandomForestRegressor(
        n_estimators=n_estimators,
        max_features=max_features,
        min_samples_leaf=min_samples_leaf,
        random_state=random_state,
        n_jobs=1,
    )
    return model.fit(x_train, y_train)


def fit_forest_classifier(
    x_train: np.ndarray,
    y_train: np.ndarray,
    n_estimators: int = 300,
    max_features: float | str = "sqrt",
    min_samples_leaf: int = 3,
    random_state: int = RANDOM_STATE,
) -> RandomForestClassifier:
    """分类森林：默认 300 棵、每次分裂看 sqrt(特征数) 列。"""
    model = RandomForestClassifier(
        n_estimators=n_estimators,
        max_features=max_features,
        min_samples_leaf=min_samples_leaf,
        random_state=random_state,
        n_jobs=1,
    )
    return model.fit(x_train, y_train)
