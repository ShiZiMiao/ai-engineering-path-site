"""第 31 章特征矩阵：复用第 30 章的 9 列，不做缩放。"""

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

FEATURE_NAMES = tuple(RAW_FEATURES)


def design_matrix(df: pd.DataFrame) -> pd.DataFrame:
    """把 9 列原始字段变成 9 列数值特征；树模型不要求缩放。

    - 成色以“八成新”为基准，轴体以“青轴”为基准，各少一列；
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
