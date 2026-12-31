"""特征矩阵与缩放：KMeans/PCA 都需要先放到同一量纲。"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from data import FEATURE_COLUMNS


@dataclass(frozen=True)
class Scaler:
    """z-score 的均值与标准差；ddof=0 与 sklearn StandardScaler 对齐。"""

    mean_: np.ndarray
    scale_: np.ndarray

    def transform(self, x: np.ndarray) -> np.ndarray:
        return (x - self.mean_) / self.scale_


def to_matrix(df: pd.DataFrame) -> np.ndarray:
    """只取 7 个行为特征；`user_id` 是索引，不是特征。"""
    return df[list(FEATURE_COLUMNS)].to_numpy(dtype=float)


def fit_scaler(x: np.ndarray) -> Scaler:
    mean = x.mean(axis=0)
    scale = x.std(axis=0, ddof=0)
    scale = np.where(scale == 0, 1.0, scale)
    return Scaler(mean_=mean, scale_=scale)


def scaled_matrix(df: pd.DataFrame) -> tuple[np.ndarray, Scaler]:
    """返回 (z-score 矩阵, scaler)。

    z-score 已把每列均值变成 0，因此 PCA 不再单独做“减均值”一步；
    这一步就是本章与第 23 章“未中心化 SVD”的分界。
    """
    x = to_matrix(df)
    scaler = fit_scaler(x)
    return scaler.transform(x), scaler


def raw_matrix(df: pd.DataFrame) -> np.ndarray:
    """未标准化矩阵；只用于展示“不缩放会怎样”的失败版本。"""
    return to_matrix(df)


def feature_table() -> pd.DataFrame:
    """正文表 32.1 的数据字典。"""
    from data import DATA_RANGES

    rows = []
    for name in FEATURE_COLUMNS:
        lo, hi, unit, desc = DATA_RANGES[name]
        rows.append(
            {
                "字段": name,
                "含义": desc,
                "单位": unit,
                "设计范围": f"{lo}–{hi}",
            }
        )
    return pd.DataFrame(rows)
