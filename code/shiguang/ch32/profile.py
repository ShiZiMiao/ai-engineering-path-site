"""簇画像：把标签变成可读的表，但命名是人的动作，不是模型输出。"""

from __future__ import annotations

import numpy as np
import pandas as pd

from data import FEATURE_COLUMNS


def cluster_profile(
    df: pd.DataFrame,
    labels: np.ndarray,
) -> pd.DataFrame:
    """每个簇的规模、占比与 7 个特征的中位数。"""
    work = df[list(FEATURE_COLUMNS)].copy()
    work["cluster"] = labels
    grouped = work.groupby("cluster", sort=True)
    profile = grouped[list(FEATURE_COLUMNS)].median()
    profile.insert(0, "n", grouped.size())
    profile.insert(1, "share", profile["n"] / len(work))
    return profile.reset_index()


def top_features_by_cluster(
    df: pd.DataFrame,
    labels: np.ndarray,
    *,
    top: int = 3,
) -> pd.DataFrame:
    """按“簇中位数相对全表中位数”的 z 分数排序，列出每个簇最突出的特征。"""
    x = df[list(FEATURE_COLUMNS)].to_numpy(dtype=float)
    med = np.median(x, axis=0)
    scale = x.std(axis=0, ddof=0)
    scale = np.where(scale == 0, 1.0, scale)
    rows = []
    for cluster in sorted(np.unique(labels)):
        cluster_med = np.median(x[labels == cluster], axis=0)
        z = (cluster_med - med) / scale
        order = np.argsort(np.abs(z))[::-1][:top]
        parts = [f"{FEATURE_COLUMNS[i]}({z[i]:+.2f})" for i in order]
        rows.append({"cluster": int(cluster), "top_features": ", ".join(parts)})
    return pd.DataFrame(rows)


def profile_with_top(
    df: pd.DataFrame,
    labels: np.ndarray,
    *,
    top: int = 3,
) -> pd.DataFrame:
    """画像表 + 每个簇的 top 特征；供 `main.py profile` 打印。"""
    profile = cluster_profile(df, labels)
    tops = top_features_by_cluster(df, labels, top=top)
    return profile.merge(tops, on="cluster", how="left")


def format_profile(profile: pd.DataFrame, digits: int = 1) -> str:
    """把画像表压成终端可读的文本；不改变数值。"""
    out = profile.copy()
    for col in FEATURE_COLUMNS:
        if col in out.columns:
            out[col] = out[col].map(lambda v: f"{v:.{digits}f}")
    out["share"] = out["share"].map(lambda v: f"{v:.1%}")
    return out.to_string(index=False)
