"""特征矩阵与缩放：第 30 章只用第 28 章已讲过的字段。"""

from __future__ import annotations

import numpy as np
import pandas as pd

START_DATE = pd.Timestamp("2024-01-01")

RAW_FEATURES = [
    "listed_price",
    "usage_months",
    "has_box",
    "condition_九成新",
    "condition_全新",
    "switch_type_红轴",
    "switch_type_茶轴",
    "switch_type_静音红轴",
    "months_since_start",
]


def design_matrix(df: pd.DataFrame) -> pd.DataFrame:
    """把 9 列原始字段变成 9 列数值特征；不包含常数列。

    - 成色以“八成新”为基准，轴体以“青轴”为基准，各少一列；
    - 常数列由 `add_constant` 在训练/预测时补，避免共线；
    - `months_since_start` 相对固定起点 2024-01-01，不用全表最小日期。
    """
    out = pd.DataFrame(index=df.index)
    out["listed_price"] = df["listed_price"].astype(float)
    out["usage_months"] = df["usage_months"].astype(float)
    out["has_box"] = (df["has_box"] == "是").astype(float)
    out["condition_九成新"] = (df["condition"] == "九成新").astype(float)
    out["condition_全新"] = (df["condition"] == "全新").astype(float)
    out["switch_type_红轴"] = (df["switch_type"] == "红轴").astype(float)
    out["switch_type_茶轴"] = (df["switch_type"] == "茶轴").astype(float)
    out["switch_type_静音红轴"] = (df["switch_type"] == "静音红轴").astype(float)
    days = (pd.to_datetime(df["listed_at"]) - START_DATE).dt.days
    out["months_since_start"] = days.astype(float) / 30.44
    return out[RAW_FEATURES]


def to_arrays(df: pd.DataFrame) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """返回 X（9 列）、回归标签、分类标签。"""
    x = design_matrix(df).to_numpy(dtype=float)
    y_reg = df["sold_price"].to_numpy(dtype=float)
    y_cls = df["is_deep_discount"].to_numpy(dtype=int)
    return x, y_reg, y_cls


def fit_scaler(x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """只在训练集上拟合 z-score 的均值/标准差；零方差列按 1 处理。"""
    mean = x.mean(axis=0)
    std = x.std(axis=0, ddof=0)
    std = np.where(std == 0.0, 1.0, std)
    return mean, std


def apply_scaler(x: np.ndarray, mean: np.ndarray, std: np.ndarray) -> np.ndarray:
    """用训练集参数做变换；验证/测试集不重新拟合。"""
    return (x - mean) / std


def add_constant(x: np.ndarray) -> np.ndarray:
    """在左侧补一列 1；设计矩阵因此是 10 列（9 特征 + 截距）。"""
    return np.column_stack([np.ones(len(x), dtype=float), x])
