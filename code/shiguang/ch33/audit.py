"""公平性审计：逻辑回归打分、阈值扫描与代理变量对照。

模型只做教学审计：`include_group=True` 的版本只用于对照“知道分组会怎样”，
不推荐上线；主线版本去掉分组，但仍保留 `seller_tenure_days` 这个代理字段。
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

from data import FEATURE_COLUMNS, LABEL
from metrics import compute_metrics, group_report

THRESHOLD = 0.5


def _matrix(df: pd.DataFrame, include_group: bool) -> np.ndarray:
    """4 个业务特征；可选追加“是否乙组”的 0/1 列。"""
    x = df[list(FEATURE_COLUMNS)].to_numpy(dtype=float)
    if include_group:
        is_yi = df["seller_group"].eq("乙").to_numpy(dtype=float)[:, None]
        x = np.hstack([x, is_yi])
    return x


def fit_scores(
    train: pd.DataFrame,
    test: pd.DataFrame,
    *,
    include_group: bool = False,
) -> tuple[LogisticRegression, np.ndarray]:
    """在 train 上标准化+拟合，在 test 上返回正类概率。"""
    x_train = _matrix(train, include_group)
    x_test = _matrix(test, include_group)
    mu = x_train.mean(axis=0)
    sd = x_train.std(axis=0)
    sd[sd == 0] = 1.0
    x_train = (x_train - mu) / sd
    x_test = (x_test - mu) / sd

    model = LogisticRegression(max_iter=2000, solver="lbfgs", random_state=2034)
    model.fit(x_train, train[LABEL].to_numpy(dtype=int))
    return model, model.predict_proba(x_test)[:, 1]


def threshold_sweep(
    frame: pd.DataFrame,
    scores: np.ndarray,
    thresholds: tuple[float, ...] = (0.3, 0.4, 0.5, 0.6, 0.7),
) -> pd.DataFrame:
    """在 val 上给每个阈值 overall + 分组读数；test 只用于最终报告。"""
    rows: list[dict[str, float | int | str]] = []
    for threshold in thresholds:
        pred = (scores >= threshold).astype(int)
        rows.append(
            {
                "threshold": threshold,
                "group": "all",
                **compute_metrics(frame[LABEL], pred),
            }
        )
        for group in pd.unique(frame["seller_group"]):
            mask = frame["seller_group"].eq(group).to_numpy()
            rows.append(
                {
                    "threshold": threshold,
                    "group": str(group),
                    **compute_metrics(frame.loc[mask, LABEL], pred[mask]),
                }
            )
    return pd.DataFrame(rows)


def proxy_compare(train: pd.DataFrame, test: pd.DataFrame) -> pd.DataFrame:
    """含分组 / 去分组但保留代理字段，两版指标并排。"""
    frames: list[pd.DataFrame] = []
    for version, include_group in (("without_group", False), ("with_group", True)):
        _, scores = fit_scores(train, test, include_group=include_group)
        pred = (scores >= THRESHOLD).astype(int)
        report = group_report(test, pred)
        report.insert(0, "version", version)
        frames.append(report)
    return pd.concat(frames, ignore_index=True)
