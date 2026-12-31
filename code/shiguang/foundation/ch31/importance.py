"""第 31 章特征重要性：不纯度重要性 + 验证集置换重要性。"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.inspection import permutation_importance

RANDOM_STATE = 31


def impurity_importance(model, feature_names: tuple[str, ...]) -> pd.DataFrame:
    """模型内部的分裂收益；回归树用方差下降，分类树用 Gini 下降。"""
    values = np.asarray(model.feature_importances_, dtype=float)
    total = float(values.sum())
    if total > 0.0:
        values = values / total
    frame = pd.DataFrame({"feature": list(feature_names), "impurity": values})
    return frame.sort_values("impurity", ascending=False, ignore_index=True)


def permutation_scores(
    model,
    x_val: np.ndarray,
    y_val: np.ndarray,
    feature_names: tuple[str, ...],
    n_repeats: int = 20,
    random_state: int = RANDOM_STATE,
) -> pd.DataFrame:
    """验证集上打乱一列，记录 MAE 变差多少；相关特征会分摊。"""
    result = permutation_importance(
        model,
        x_val,
        y_val,
        scoring="neg_mean_absolute_error",
        n_repeats=n_repeats,
        random_state=random_state,
        n_jobs=1,
    )
    frame = pd.DataFrame(
        {
            "feature": list(feature_names),
            "permutation_mean": result.importances_mean,
            "permutation_std": result.importances_std,
        }
    )
    return frame.sort_values("permutation_mean", ascending=False, ignore_index=True)


def merge_importance(impurity: pd.DataFrame, permutation: pd.DataFrame) -> pd.DataFrame:
    """按特征合并两种排序；不保证排序一致，差异本身是教学点。"""
    merged = impurity.merge(permutation, on="feature", how="outer")
    return merged.sort_values("impurity", ascending=False, ignore_index=True)
