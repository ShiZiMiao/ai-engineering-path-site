"""异常检测：到最近质心的距离 + 分位数阈值。

这是“谁不像任何一群人”的入门做法；不做风控策略、不做处置、不做反作弊。
12 个注入标签只用于最后的构造检查，不参与拟合/选 k/定阈值。
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from data import FEATURE_COLUMNS


def distance_to_nearest(x: np.ndarray, centers: np.ndarray) -> np.ndarray:
    """每个点到最近质心的欧氏距离；越大越“不像任何一群人”。"""
    d2 = ((x[:, None, :] - centers[None, :, :]) ** 2).sum(axis=2)
    return np.sqrt(d2.min(axis=1))


def flag_top_share(scores: np.ndarray, share: float = 0.02) -> np.ndarray:
    """按复核容量取前 share；这是容量假设，不是“知道异常有多少”。"""
    if not 0 < share < 1:
        raise ValueError("share 必须在 (0, 1) 内")
    n = max(1, int(round(len(scores) * share)))
    order = np.argsort(scores)[::-1][:n]
    flags = np.zeros(len(scores), dtype=bool)
    flags[order] = True
    return flags


@dataclass(frozen=True)
class InjectedCheck:
    n_flagged: int
    tp: int
    fp: int
    fn: int
    precision: float
    recall: float


def evaluate_injected(flags: np.ndarray, truth: pd.DataFrame) -> InjectedCheck:
    """只对 12 个注入标签做一次 in-sample 检查；不是泛化指标。"""
    injected = truth["is_injected_outlier"].to_numpy(dtype=bool)
    tp = int((flags & injected).sum())
    fp = int((flags & ~injected).sum())
    fn = int((~flags & injected).sum())
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    return InjectedCheck(
        n_flagged=int(flags.sum()),
        tp=tp,
        fp=fp,
        fn=fn,
        precision=float(precision),
        recall=float(recall),
    )


def review_table(
    df: pd.DataFrame,
    scores: np.ndarray,
    flags: np.ndarray,
    *,
    top: int = 20,
) -> pd.DataFrame:
    """给人工复核的清单：只含 user_id、异常分数和 7 个行为特征。"""
    order = np.argsort(scores)[::-1][:top]
    table = df.iloc[order][["user_id", *FEATURE_COLUMNS]].copy()
    table.insert(1, "distance", scores[order])
    table.insert(2, "flagged", flags[order])
    return table.reset_index(drop=True)


def top_k_with_truth(
    df: pd.DataFrame,
    scores: np.ndarray,
    truth: pd.DataFrame,
    *,
    top: int = 20,
) -> pd.DataFrame:
    """教学检查表：带隐藏标签，只用于正文/报告，不交给复核人。"""
    order = np.argsort(scores)[::-1][:top]
    table = df.iloc[order][["user_id", *FEATURE_COLUMNS]].copy()
    table.insert(1, "distance", scores[order])
    table["is_injected"] = truth.iloc[order]["is_injected_outlier"].to_numpy()
    table["outlier_type"] = truth.iloc[order]["outlier_type"].to_numpy()
    table["is_normal_extreme"] = truth.iloc[order]["is_normal_extreme"].to_numpy()
    return table.reset_index(drop=True)


def isolation_flags(
    x_scaled: np.ndarray,
    *,
    contamination: float = 0.02,
    seed: int = 2032,
) -> tuple[np.ndarray, np.ndarray]:
    """L3 工具对照：IsolationForest；contamination 是假设，不是真实污染率。"""
    from sklearn.ensemble import IsolationForest

    model = IsolationForest(
        n_estimators=200,
        contamination=contamination,
        random_state=seed,
    )
    pred = model.fit_predict(x_scaled)
    scores = -model.score_samples(x_scaled)
    return pred == -1, scores


def reconstruction_flags(
    x_scaled: np.ndarray,
    *,
    n_components: int = 2,
    share: float = 0.02,
) -> tuple[np.ndarray, np.ndarray]:
    """L3 对照：PCA 重构误差越大越异常。"""
    from pca import reconstruction_error

    scores = reconstruction_error(x_scaled, n_components=n_components)
    return flag_top_share(scores, share=share), scores
