"""第 31 章 GBDT：sklearn HistGradientBoosting 主线，LightGBM 工具对照。"""

from __future__ import annotations

import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor

RANDOM_STATE = 31


def fit_hist_regressor(
    x_train: np.ndarray,
    y_train: np.ndarray,
    max_iter: int = 200,
    learning_rate: float = 0.05,
    max_leaf_nodes: int = 15,
    min_samples_leaf: int = 10,
    l2_regularization: float = 1.0,
    random_state: int = RANDOM_STATE,
) -> HistGradientBoostingRegressor:
    """sklearn 的直方图 GBDT；固定 max_iter，保证与其它模型同口径。

    不使用内置 early_stopping，因为它的验证切分来自训练集内部；
    本章把早停放在 LightGBM 对照里，用外置 val 演示。
    """
    model = HistGradientBoostingRegressor(
        max_iter=max_iter,
        learning_rate=learning_rate,
        max_leaf_nodes=max_leaf_nodes,
        min_samples_leaf=min_samples_leaf,
        l2_regularization=l2_regularization,
        early_stopping=False,
        random_state=random_state,
    )
    return model.fit(x_train, y_train)


def lightgbm_available() -> bool:
    """只检查能否 import；不把 LightGBM 变成 L1 的硬依赖。"""
    try:
        import lightgbm  # noqa: F401
    except (ImportError, OSError):
        return False
    return True


def fit_lgbm_regressor(
    x_train: np.ndarray,
    y_train: np.ndarray,
    x_val: np.ndarray,
    y_val: np.ndarray,
    n_estimators: int = 500,
    learning_rate: float = 0.05,
    num_leaves: int = 15,
    min_child_samples: int = 10,
    random_state: int = RANDOM_STATE,
):
    """LightGBM 最小对照：外置验证集早停；未安装时由调用方 skip。"""
    import lightgbm as lgb

    model = lgb.LGBMRegressor(
        n_estimators=n_estimators,
        learning_rate=learning_rate,
        num_leaves=num_leaves,
        min_child_samples=min_child_samples,
        subsample=0.8,
        subsample_freq=1,
        colsample_bytree=0.8,
        reg_lambda=1.0,
        random_state=random_state,
        n_jobs=1,
        verbose=-1,
    )
    model.fit(
        x_train,
        y_train,
        eval_set=[(x_val, y_val)],
        callbacks=[
            lgb.early_stopping(stopping_rounds=50, verbose=False),
            lgb.log_evaluation(period=0),
        ],
    )
    return model
