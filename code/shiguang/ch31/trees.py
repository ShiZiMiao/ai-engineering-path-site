"""第 31 章决策树：拟合、规则导出、深度/叶大小曲线。"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor, export_text

RANDOM_STATE = 31


def fit_tree_regressor(
    x_train: np.ndarray,
    y_train: np.ndarray,
    max_depth: int | None = 3,
    min_samples_leaf: int = 8,
    random_state: int = RANDOM_STATE,
) -> DecisionTreeRegressor:
    """回归树：叶节点取均值，分裂准则为 squared_error（方差下降）。"""
    model = DecisionTreeRegressor(
        max_depth=max_depth,
        min_samples_leaf=min_samples_leaf,
        random_state=random_state,
    )
    return model.fit(x_train, y_train)


def fit_tree_classifier(
    x_train: np.ndarray,
    y_train: np.ndarray,
    max_depth: int = 3,
    min_samples_leaf: int = 8,
    random_state: int = RANDOM_STATE,
) -> DecisionTreeClassifier:
    """分类树：叶节点投票，分裂准则为 Gini。"""
    model = DecisionTreeClassifier(
        max_depth=max_depth,
        min_samples_leaf=min_samples_leaf,
        criterion="gini",
        random_state=random_state,
    )
    return model.fit(x_train, y_train)


def rules_text(
    model: DecisionTreeRegressor | DecisionTreeClassifier,
    feature_names: tuple[str, ...],
) -> str:
    """导出可读的 if/else 规则；中文特征名只在这里出现。"""
    return export_text(model, feature_names=list(feature_names), decimals=2)


def tree_size(model: DecisionTreeRegressor | DecisionTreeClassifier) -> dict[str, int]:
    """返回实际深度与叶节点数；深度可能小于 max_depth。"""
    return {
        "depth": int(model.get_depth()),
        "leaves": int(model.get_n_leaves()),
        "nodes": int(model.tree_.node_count),
    }


def depth_curve(
    x_train: np.ndarray,
    y_train: np.ndarray,
    x_val: np.ndarray,
    y_val: np.ndarray,
    depths: tuple[int, ...] = tuple(range(1, 7)),
    min_samples_leaf: int = 8,
) -> pd.DataFrame:
    """逐个 max_depth 拟合，记录 train/val MAE；val 只用于选复杂度。"""
    rows: list[dict[str, float]] = []
    for depth in depths:
        model = fit_tree_regressor(
            x_train,
            y_train,
            max_depth=depth,
            min_samples_leaf=min_samples_leaf,
        )
        train_mae = float(mean_absolute_error(y_train, model.predict(x_train)))
        val_mae = float(mean_absolute_error(y_val, model.predict(x_val)))
        rows.append(
            {
                "max_depth": float(depth),
                "train_mae": train_mae,
                "val_mae": val_mae,
                "leaves": float(model.get_n_leaves()),
            }
        )
    return pd.DataFrame(rows)


def leaf_curve(
    x_train: np.ndarray,
    y_train: np.ndarray,
    x_val: np.ndarray,
    y_val: np.ndarray,
    max_depth: int = 6,
    leaf_sizes: tuple[int, ...] = (1, 2, 4, 8, 16, 32),
) -> pd.DataFrame:
    """固定深度，扫最小叶样本数；回答“叶太大/太小时各发生什么”。"""
    rows: list[dict[str, float]] = []
    for leaf in leaf_sizes:
        model = fit_tree_regressor(
            x_train,
            y_train,
            max_depth=max_depth,
            min_samples_leaf=leaf,
        )
        rows.append(
            {
                "max_depth": float(max_depth),
                "min_samples_leaf": float(leaf),
                "train_mae": float(mean_absolute_error(y_train, model.predict(x_train))),
                "val_mae": float(mean_absolute_error(y_val, model.predict(x_val))),
                "leaves": float(model.get_n_leaves()),
            }
        )
    return pd.DataFrame(rows)
