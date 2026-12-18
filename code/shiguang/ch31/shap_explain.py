"""第 31 章 SHAP 基础：TreeExplainer 的全局与局部阅读。

SHAP 只解释模型输出，不解释现实因果；相关特征会分摊贡献。
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def require_shap():
    """延迟 import；未安装时给出可执行的安装提示。"""
    try:
        import shap
    except (ImportError, OSError) as exc:
        raise RuntimeError(
            "未安装 shap 或依赖不可用；在 ch31 目录运行 python -m pip install -r requirements.txt"
        ) from exc
    return shap


def make_explainer(model):
    """树模型用 TreeExplainer；本章主示例是 sklearn 随机森林。"""
    shap = require_shap()
    return shap.TreeExplainer(model)


def expected_value(explainer) -> float:
    """回归取标量；二分类取正类基准值。"""
    values = np.asarray(explainer.expected_value, dtype=float).ravel()
    return float(values[-1])


def shap_frame(explainer, x: np.ndarray, feature_names: tuple[str, ...]) -> pd.DataFrame:
    """把 shap_values 统一成 (n_rows, n_features) 的 DataFrame。"""
    values = explainer.shap_values(x)
    if isinstance(values, list):
        values = values[-1]
    array = np.asarray(values, dtype=float)
    if array.ndim == 3:
        array = array[:, :, -1]
    return pd.DataFrame(array, columns=list(feature_names))


def global_importance(shap_values: pd.DataFrame) -> pd.DataFrame:
    """mean(|SHAP|)：全局重要性；不区分正负方向。"""
    frame = pd.DataFrame(
        {
            "feature": shap_values.columns,
            "mean_abs_shap": shap_values.abs().mean(axis=0).to_numpy(dtype=float),
        }
    )
    return frame.sort_values("mean_abs_shap", ascending=False, ignore_index=True)


def waterfall_table(
    explainer,
    shap_values: pd.DataFrame,
    row: int = 0,
    top_k: int | None = None,
) -> pd.DataFrame:
    """单条预测的局部贡献；默认列全部特征，cumulative 从 base 加到 prediction。"""
    contributions = shap_values.iloc[row].copy()
    order = contributions.abs().sort_values(ascending=False).index
    if top_k is not None:
        order = order[:top_k]
    table = pd.DataFrame(
        {
            "feature": order,
            "shap_value": contributions.loc[order].to_numpy(dtype=float),
        }
    ).sort_values("shap_value", ascending=False, ignore_index=True)
    table["cumulative"] = expected_value(explainer) + table["shap_value"].cumsum()
    return table


def additivity_error(
    model,
    explainer,
    x: np.ndarray,
    shap_values: pd.DataFrame,
) -> float:
    """检查 base + ΣSHAP 与模型预测的最大绝对差；用于测试，不用于业务。"""
    predictions = np.asarray(model.predict(x), dtype=float)
    reconstructed = expected_value(explainer) + shap_values.sum(axis=1).to_numpy(dtype=float)
    return float(np.max(np.abs(predictions - reconstructed)))
