"""第 31 章同表对照：线性基线、单树、随机森林、GBDT/LightGBM。"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from baseline import price_baseline, rule_score, threshold_by_f1
from boosting import fit_hist_regressor, fit_lgbm_regressor, lightgbm_available
from forest import fit_forest_regressor
from metrics import classification_metrics, regression_metrics
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from trees import fit_tree_classifier, fit_tree_regressor


@dataclass
class RegressionModels:
    """训练集上拟合好的回归模型；test 只在 report 里碰一次。"""

    linear: LinearRegression
    tree: object
    forest: object
    hist: object
    lgbm: object | None


@dataclass
class ClassificationModels:
    """分类只做同构对照：逻辑回归 + 固定复杂度单树 + 规则基线阈值。"""

    logistic: Pipeline
    tree: object
    rule_threshold: float


def fit_regression_models(train: pd.DataFrame, val: pd.DataFrame) -> RegressionModels:
    """同一 train 拟合所有回归模型；LightGBM 用 val 早停。"""
    from features import to_arrays

    x_train, y_train, _ = to_arrays(train)
    x_val, y_val, _ = to_arrays(val)
    lgbm = fit_lgbm_regressor(x_train, y_train, x_val, y_val) if lightgbm_available() else None
    return RegressionModels(
        linear=LinearRegression().fit(x_train, y_train),
        tree=fit_tree_regressor(x_train, y_train),
        forest=fit_forest_regressor(x_train, y_train),
        hist=fit_hist_regressor(x_train, y_train),
        lgbm=lgbm,
    )


def regression_rows(df: pd.DataFrame, models: RegressionModels) -> pd.DataFrame:
    """返回 MAE/RMSE/R² 对照表；df 可以是 val 或 test。"""
    from features import to_arrays

    x, y, _ = to_arrays(df)
    rows: list[dict[str, object]] = [
        {
            "model": "baseline 0.85*price",
            **regression_metrics(y, price_baseline(df)),
        },
        {
            "model": "linear regression",
            **regression_metrics(y, models.linear.predict(x)),
        },
        {
            "model": "decision tree",
            **regression_metrics(y, models.tree.predict(x)),
        },
        {
            "model": "random forest",
            **regression_metrics(y, models.forest.predict(x)),
        },
        {
            "model": "hist gbdt",
            **regression_metrics(y, models.hist.predict(x)),
        },
    ]
    if models.lgbm is not None:
        rows.append({"model": "lightgbm", **regression_metrics(y, models.lgbm.predict(x))})
    return pd.DataFrame(rows)


def fit_classification_models(train: pd.DataFrame, val: pd.DataFrame) -> ClassificationModels:
    """同一 train 拟合逻辑回归与单树；`C=1e6` 近似关闭正则，对齐第 30 章。"""
    from features import to_arrays

    x_train, _, y_train = to_arrays(train)
    _, _, y_val = to_arrays(val)
    rule_threshold, _ = threshold_by_f1(y_val, rule_score(val))
    logistic = Pipeline(
        [
            ("scaler", StandardScaler()),
            ("model", LogisticRegression(C=1e6, max_iter=1000)),
        ]
    ).fit(x_train, y_train)
    tree = fit_tree_classifier(x_train, y_train)
    return ClassificationModels(
        logistic=logistic,
        tree=tree,
        rule_threshold=rule_threshold,
    )


def classification_rows(df: pd.DataFrame, models: ClassificationModels) -> pd.DataFrame:
    """对任意 df 出分类对照表；df 为 val 或 test。"""
    from features import to_arrays

    x, _, y = to_arrays(df)
    rows = [
        {
            "model": f"rule score @ {models.rule_threshold:.3f}",
            **classification_metrics(
                y,
                rule_score(df),
                threshold=models.rule_threshold,
            ),
        },
        {
            "model": "logistic @ 0.500",
            **classification_metrics(y, models.logistic.predict_proba(x)[:, 1]),
        },
        {
            "model": "tree @ 0.500",
            **classification_metrics(y, models.tree.predict_proba(x)[:, 1]),
        },
    ]
    return pd.DataFrame(rows)


def best_regression_name(rows: pd.DataFrame) -> str:
    """按验证集 MAE 选一个“本章推荐”，不把差异自动解释成显著。"""
    best = rows.loc[rows["mae"].idxmin()]
    return str(best["model"])


def baseline_mae(rows: pd.DataFrame) -> float:
    """取规则基线 MAE，供报告写“有没有赢基线”。"""
    value = rows.loc[rows["model"] == "baseline 0.85*price", "mae"].iloc[0]
    return float(value)


def linear_mae(rows: pd.DataFrame) -> float:
    """取线性回归 MAE，供报告写“树有没有赢线性”。"""
    value = rows.loc[rows["model"] == "linear regression", "mae"].iloc[0]
    return float(value)


def metric_value(rows: pd.DataFrame, model: str, metric: str) -> float:
    """按模型名取一个指标；模型不存在时返回 nan。"""
    subset = rows.loc[rows["model"] == model, metric]
    return float(subset.iloc[0]) if len(subset) else float("nan")


def finite_predictions(model, x: np.ndarray) -> bool:
    """检查预测是否有限；check 用。"""
    return bool(np.isfinite(model.predict(x)).all())
