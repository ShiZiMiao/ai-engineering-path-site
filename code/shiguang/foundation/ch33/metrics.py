"""分组指标：选择率、TPR、FPR、PPV、准确率与 Wilson 区间。

所有比例都用同一套混淆计数；分母为 0 时返回 nan，不把“没有样本”
伪装成 0。界面只负责格式化，不在这里做业务判断。
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

from data import LABEL


def confusion_counts(y_true, y_pred) -> tuple[int, int, int, int]:
    """返回 (TP, FP, TN, FN)。"""
    y = np.asarray(y_true, dtype=int)
    p = np.asarray(y_pred, dtype=int)
    tp = int(((y == 1) & (p == 1)).sum())
    fp = int(((y == 0) & (p == 1)).sum())
    tn = int(((y == 0) & (p == 0)).sum())
    fn = int(((y == 1) & (p == 0)).sum())
    return tp, fp, tn, fn


def _div(num: float, den: float) -> float:
    return float(num) / float(den) if den else float("nan")


def compute_metrics(y_true, y_pred) -> dict[str, float | int]:
    """一组预测的完整读数；分母为 0 的指标是 nan。"""
    tp, fp, tn, fn = confusion_counts(y_true, y_pred)
    n = tp + fp + tn + fn
    return {
        "n": n,
        "positives": tp + fn,
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "selection_rate": _div(tp + fp, n),
        "tpr": _div(tp, tp + fn),
        "fpr": _div(fp, fp + tn),
        "ppv": _div(tp, tp + fp),
        "accuracy": _div(tp + tn, n),
    }


def wilson_ci(successes: int, total: int, z: float = 1.96) -> tuple[float, float]:
    """二项比例的 Wilson 95% 区间；小样本比正态近似稳。"""
    if total == 0:
        return float("nan"), float("nan")
    p = successes / total
    denom = 1.0 + z * z / total
    centre = (p + z * z / (2.0 * total)) / denom
    half = z * math.sqrt(p * (1.0 - p) / total + z * z / (4.0 * total * total)) / denom
    return max(0.0, centre - half), min(1.0, centre + half)


def group_report(df: pd.DataFrame, y_pred, group_col: str = "seller_group") -> pd.DataFrame:
    """按组分行的指标表；y_pred 与 df 行对齐。"""
    pred = np.asarray(y_pred, dtype=int)
    rows: list[dict[str, float | int | str]] = []
    for group in pd.unique(df[group_col]):
        mask = df[group_col].eq(group).to_numpy()
        row = {"group": str(group), **compute_metrics(df.loc[mask, LABEL], pred[mask])}
        rows.append(row)
    return pd.DataFrame(rows)


def _ci_text(row: pd.Series, a: str, b: str) -> str:
    lo, hi = wilson_ci(int(row[a]), int(row[a]) + int(row[b]))
    return f"[{lo:.2f}, {hi:.2f}]"


def format_report(report: pd.DataFrame) -> pd.DataFrame:
    """给命令行/正文用的窄表：TPR/FPR 带 95% 区间。"""
    out = report.copy()
    out["tpr_95ci"] = [_ci_text(row, "tp", "fn") for _, row in out.iterrows()]
    out["fpr_95ci"] = [_ci_text(row, "fp", "tn") for _, row in out.iterrows()]
    return out[
        [
            "group",
            "n",
            "positives",
            "selection_rate",
            "tpr",
            "tpr_95ci",
            "fpr",
            "fpr_95ci",
            "ppv",
            "accuracy",
        ]
    ]
