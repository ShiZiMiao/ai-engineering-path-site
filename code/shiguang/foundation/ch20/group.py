"""按订单状态聚合，演示 size、count、sum、mean 与 nunique。"""

from __future__ import annotations

import pandas as pd

STATUS_ORDER = ["已完成", "已取消", "退款中", "未知"]


def summarize_by_status(df: pd.DataFrame) -> pd.DataFrame:
    """每个状态一行：行数、金额非空数、订单数、金额合计、金额均值。"""
    summary = (
        df.groupby("status", dropna=False)
        .agg(
            lines=("order_id", "size"),
            amount_count=("amount", "count"),
            orders=("order_id", "nunique"),
            amount_sum=("amount", "sum"),
            amount_mean=("amount", "mean"),
        )
        .reset_index()
    )
    summary["status"] = pd.Categorical(summary["status"], categories=STATUS_ORDER, ordered=True)
    return summary.sort_values("status").reset_index(drop=True)
