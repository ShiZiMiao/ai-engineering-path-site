"""对照：不标准化 vs 标准化；同一 k 下的簇规模与轮廓系数。"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics import silhouette_score

from data import FEATURE_COLUMNS
from features import raw_matrix, scaled_matrix
from kmeans import fit_kmeans


def raw_vs_scaled(
    df: pd.DataFrame,
    *,
    k: int = 4,
    seed: int = 2032,
) -> pd.DataFrame:
    """同一 k、同一 seed，分别在不缩放/缩放矩阵上拟合。"""
    x_raw = raw_matrix(df)
    x_scaled, _ = scaled_matrix(df)
    rows = []
    for scheme, x in (("raw", x_raw), ("scaled", x_scaled)):
        result = fit_kmeans(x, k, seed=seed)
        n_labels = len(np.unique(result.labels))
        sil_raw = silhouette_score(x_raw, result.labels) if n_labels > 1 else float("nan")
        sil_scaled = silhouette_score(x_scaled, result.labels) if n_labels > 1 else float("nan")
        for cluster in range(k):
            mask = result.labels == cluster
            rows.append(
                {
                    "scheme": scheme,
                    "cluster": cluster,
                    "n": int(mask.sum()),
                    "share": float(mask.mean()),
                    "median_gmv": float(np.median(df.loc[mask, "gmv_90d"])) if mask.any() else 0.0,
                    "median_orders": float(np.median(df.loc[mask, "orders_90d"]))
                    if mask.any()
                    else 0.0,
                    "silhouette_raw": float(sil_raw),
                    "silhouette_scaled": float(sil_scaled),
                    "inertia": result.inertia,
                }
            )
    return pd.DataFrame(rows)


def cluster_size_table(df: pd.DataFrame, labels: np.ndarray) -> pd.DataFrame:
    """簇规模与两个关键特征的中位数；用于快速看分群是否塌成一组。"""
    work = df[list(FEATURE_COLUMNS)].copy()
    work["cluster"] = labels
    out = work.groupby("cluster", sort=True).agg(
        n=("orders_90d", "size"),
        median_orders=("orders_90d", "median"),
        median_gmv=("gmv_90d", "median"),
        median_return=("return_rate", "median"),
    )
    out["share"] = out["n"] / len(work)
    return out.reset_index()
