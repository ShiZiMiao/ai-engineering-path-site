"""P1 误差分析：切片、残差、badcase 与配对比较。

误差分析不是再报一个总分；它要回答“哪类挂牌错得多、错在哪个方向、
下一步改数据/特征/模型/标签中的哪一个”。
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from baseline import prepare
from metrics import mae, p95_abs_error, rmse


def price_frame(frame: pd.DataFrame, predictions: np.ndarray) -> pd.DataFrame:
    """把 val 已成交行与预测拼在一起，供切片和 badcase 使用。"""
    base = prepare(frame).reset_index(drop=True)
    out = base.copy()
    out["pred"] = np.asarray(predictions, dtype=float)
    out["residual"] = out["sold_price_num"] - out["pred"]
    out["abs_err"] = out["residual"].abs()
    if len(out):
        codes = pd.qcut(out["sold_price_num"], q=4, labels=False, duplicates="drop")
        labels = {0: "Q1 低价", 1: "Q2 中低", 2: "Q3 中高", 3: "Q4 高价"}
        out["price_band"] = codes.map(labels).fillna("未分箱").astype(object)
    else:
        out["price_band"] = pd.Series(dtype=object)
    return out


def slice_price(frame: pd.DataFrame, by: str) -> pd.DataFrame:
    """按一列切片，返回 n / MAE / RMSE / P95 / 平均残差。"""
    grouped = frame.groupby(by, dropna=False, observed=True)
    rows: list[dict[str, object]] = []
    for key, group in grouped:
        rows.append(
            {
                by: key,
                "n": len(group),
                "mae": mae(group["sold_price_num"], group["pred"]),
                "rmse": rmse(group["sold_price_num"], group["pred"]),
                "p95": p95_abs_error(group["sold_price_num"], group["pred"]),
                "mean_residual": float(group["residual"].mean()),
            }
        )
    return pd.DataFrame(rows).sort_values("n", ascending=False).reset_index(drop=True)


def price_badcases(frame: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    """每个品类×价格段先取一条最大误差，再用绝对误差补足。

    这样 top 10 不会全落在高价数码；读者仍可按 abs_err 读大小，
    同时能看到小品类/缺失组的个体样本。
    """
    columns = [
        "listing_id",
        "category_clean",
        "model_clean",
        "condition_clean",
        "usage_clean",
        "price_band",
        "sold_price_num",
        "pred",
        "residual",
        "abs_err",
        "model_missing",
        "condition_missing",
        "usage_missing",
        "has_box_missing",
        "title",
    ]
    available = [name for name in columns if name in frame.columns]
    ordered = frame.sort_values("abs_err", ascending=False)
    group_columns = ["category_clean", "price_band"]
    if all(name in ordered.columns for name in group_columns):
        per_group = ordered.groupby(group_columns, observed=True).head(1)
    else:
        per_group = ordered.groupby("category_clean", observed=True).head(1)
    picks = per_group.sort_values("abs_err", ascending=False).head(n)
    if len(picks) < n:
        extra = ordered[~ordered.index.isin(picks.index)].head(n - len(picks))
        picks = pd.concat([picks, extra])
    return (
        picks.sort_values("abs_err", ascending=False)
        .head(n)
        .loc[:, available]
        .reset_index(drop=True)
    )


def risk_frame(
    frame: pd.DataFrame,
    scores: np.ndarray,
    capacity_frac: float = 0.05,
) -> pd.DataFrame:
    """把 val 全部行、分数与是否进入复核容量拼在一起。"""
    base = prepare(frame).reset_index(drop=True)
    out = base.copy()
    out["score"] = np.asarray(scores, dtype=float)
    out["positive"] = pd.to_numeric(out["risk_label"], errors="coerce").fillna(0).astype(int)
    capacity = max(1, int(round(capacity_frac * len(out))))
    order = np.argsort(-out["score"].to_numpy(dtype=float), kind="stable")[:capacity]
    out["selected"] = 0
    out.loc[out.index[order], "selected"] = 1
    out["capacity"] = capacity
    return out


def slice_risk(frame: pd.DataFrame, by: str) -> pd.DataFrame:
    """切片内看：正例数、进容量数、TP/FP、Recall/精确率。"""
    grouped = frame.groupby(by, dropna=False, observed=True)
    rows: list[dict[str, object]] = []
    for key, group in grouped:
        positives = int(group["positive"].sum())
        selected = int(group["selected"].sum())
        tp = int(((group["positive"] == 1) & (group["selected"] == 1)).sum())
        fp = selected - tp
        rows.append(
            {
                by: key,
                "n": len(group),
                "positives": positives,
                "selected": selected,
                "tp": tp,
                "fp": fp,
                "recall": tp / positives if positives else float("nan"),
                "precision": tp / selected if selected else float("nan"),
            }
        )
    return pd.DataFrame(rows).sort_values("n", ascending=False).reset_index(drop=True)


def risk_badcases(frame: pd.DataFrame, n: int = 5) -> tuple[pd.DataFrame, pd.DataFrame]:
    """返回 (漏报的 near miss, 误报的 top 分数)。"""
    columns = [
        "listing_id",
        "category_clean",
        "model_clean",
        "condition_clean",
        "seller_tenure_days",
        "score",
        "positive",
        "selected",
        "price_num",
        "price_invalid",
        "gap_missing",
        "title",
        "title_model_match",
    ]
    available = [name for name in columns if name in frame.columns]
    false_negative = (
        frame[(frame["positive"] == 1) & (frame["selected"] == 0)]
        .sort_values("score", ascending=False)
        .head(n)
        .loc[:, available]
        .reset_index(drop=True)
    )
    false_positive = (
        frame[(frame["positive"] == 0) & (frame["selected"] == 1)]
        .sort_values("score", ascending=False)
        .head(n)
        .loc[:, available]
        .reset_index(drop=True)
    )
    return false_negative, false_positive


def price_band_summary(
    frame: pd.DataFrame,
    baseline: np.ndarray,
    model: np.ndarray,
) -> pd.DataFrame:
    """图 35.2 的数据：每个价格段的 n、基线 MAE、模型 MAE。"""
    base = price_frame(frame, model)
    base["baseline_pred"] = np.asarray(baseline, dtype=float)
    base["baseline_abs_err"] = (base["sold_price_num"] - base["baseline_pred"]).abs()
    rows: list[dict[str, object]] = []
    for key, group in base.groupby("price_band", observed=True):
        rows.append(
            {
                "price_band": key,
                "n": len(group),
                "baseline_mae": float(group["baseline_abs_err"].mean()),
                "model_mae": float(group["abs_err"].mean()),
            }
        )
    order = {name: i for i, name in enumerate(["Q1 低价", "Q2 中低", "Q3 中高", "Q4 高价"])}
    result = pd.DataFrame(rows)
    result["_order"] = result["price_band"].map(order).fillna(99)
    return result.sort_values("_order").drop(columns="_order").reset_index(drop=True)


def seller_scope(frame: pd.DataFrame, train_sellers: set[str]) -> pd.Series:
    """seen = 该 seller 在 train 出现过；unseen = 只在 val 出现。"""
    return frame["seller_id"].map(lambda value: "seen" if value in train_sellers else "unseen")


def slice_seller_scope(
    frame: pd.DataFrame,
    train_sellers: set[str],
    score_column: str,
    capacity_frac: float = 0.05,
) -> pd.DataFrame:
    """L3：seen/unseen seller 的性能切片；只报告，不做公平性结论。"""
    out = frame.copy()
    out["seller_scope"] = seller_scope(out, train_sellers)
    capacity = max(1, int(round(capacity_frac * len(out))))
    order = np.argsort(-out[score_column].to_numpy(dtype=float), kind="stable")[:capacity]
    out["selected"] = 0
    out.loc[out.index[order], "selected"] = 1
    rows: list[dict[str, object]] = []
    for key, group in out.groupby("seller_scope", observed=True):
        positives = int(group["positive"].sum())
        selected = int(group["selected"].sum())
        tp = int(((group["positive"] == 1) & (group["selected"] == 1)).sum())
        rows.append(
            {
                "seller_scope": key,
                "n": len(group),
                "positives": positives,
                "base_rate": positives / len(group) if len(group) else float("nan"),
                "selected": selected,
                "tp": tp,
                "recall": tp / positives if positives else float("nan"),
                "precision": tp / selected if selected else float("nan"),
            }
        )
    return pd.DataFrame(rows).reset_index(drop=True)


@dataclass(frozen=True)
class BootstrapResult:
    mean_diff: float
    low: float
    high: float
    n_boot: int


def paired_bootstrap_mae_diff(
    y_true: np.ndarray,
    pred_a: np.ndarray,
    pred_b: np.ndarray,
    n_boot: int = 2_000,
    seed: int = 2035,
) -> BootstrapResult:
    """配对 bootstrap：同一批 val 行上，MAE(a) − MAE(b) 的区间。"""
    y = np.asarray(y_true, dtype=float)
    a = np.asarray(pred_a, dtype=float)
    b = np.asarray(pred_b, dtype=float)
    if not (len(y) == len(a) == len(b)):
        raise ValueError("y_true 与两组预测长度不一致")
    rng = np.random.default_rng(seed)
    diffs = np.empty(n_boot, dtype=float)
    n = len(y)
    for i in range(n_boot):
        index = rng.integers(0, n, n)
        diffs[i] = np.mean(np.abs(y[index] - a[index])) - np.mean(np.abs(y[index] - b[index]))
    return BootstrapResult(
        mean_diff=float(np.mean(np.abs(y - a)) - np.mean(np.abs(y - b))),
        low=float(np.percentile(diffs, 2.5)),
        high=float(np.percentile(diffs, 97.5)),
        n_boot=n_boot,
    )
