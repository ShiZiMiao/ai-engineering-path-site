"""本章用到的描述统计与分组汇总；不做统计推断。"""

from __future__ import annotations

import pandas as pd


def amount_lines(lines: pd.DataFrame) -> pd.DataFrame:
    """金额图使用的 39 行：已完成且 price/quantity 齐全。"""
    completed = lines["status"].eq("已完成") & lines["amount"].notna()
    return lines.loc[completed].copy()


def summary_stats(values: pd.Series) -> dict[str, float]:
    """返回 n/均值/中位数/标准差/Q1/Q3/IQR/上下界。"""
    clean = values.dropna()
    q1, q3 = (float(value) for value in clean.quantile([0.25, 0.75]))
    iqr = q3 - q1
    return {
        "n": int(clean.size),
        "mean": float(clean.mean()),
        "median": float(clean.median()),
        "std": float(clean.std()),
        "q1": q1,
        "q3": q3,
        "iqr": iqr,
        "lower_fence": q1 - 1.5 * iqr,
        "upper_fence": q3 + 1.5 * iqr,
    }


def flag_outliers_iqr(values: pd.Series) -> pd.Series:
    """用 1.5×IQR 规则标异常；返回与输入同索引的布尔 Series。"""
    stats = summary_stats(values)
    return (values < stats["lower_fence"]) | (values > stats["upper_fence"])


def category_summary(lines: pd.DataFrame) -> pd.DataFrame:
    """按品类汇总 GMV、行数、订单数与占比；行数/订单数含所有状态。"""
    completed = amount_lines(lines)
    gmv = completed.groupby("category", dropna=False)["amount"].sum()
    lines_all = lines.groupby("category", dropna=False).size()
    orders_all = lines.groupby("category", dropna=False)["order_id"].nunique()
    summary = pd.DataFrame(
        {
            "gmv": gmv,
            "lines": lines_all,
            "orders": orders_all,
        }
    ).fillna(0)
    total = float(summary["gmv"].sum())
    summary["share"] = summary["gmv"] / total if total else 0.0
    return summary.sort_values("gmv", ascending=False)


def pearson_r(lines: pd.DataFrame) -> float:
    """已完成且金额完整的 39 行里，quantity 与 unit_price 的 Pearson r。"""
    pairs = amount_lines(lines)
    return float(pairs["quantity"].corr(pairs["unit_price"]))


def pair_count(lines: pd.DataFrame) -> int:
    """已完成且金额完整的行数；本章为 39。"""
    return int(len(amount_lines(lines)))
