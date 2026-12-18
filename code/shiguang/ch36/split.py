"""按 `listed_at` 日期边界切约 70/15/15（实际 3472/736/742）。

P1 只允许用 train 拟合特征/基线/模型、val 定验收线/选阈值，test 只在
第 36 章冻结后执行一次 T1 评测；T2 不开箱。
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class Splits:
    train: pd.DataFrame
    val: pd.DataFrame
    test: pd.DataFrame


def parse_dates(values: pd.Series) -> pd.Series:
    """兼容 `2024-07-01`、`2024/7/1`、`20240701` 三种教学格式。"""
    parsed = pd.to_datetime(values, errors="coerce", format="mixed")
    if parsed.isna().any():
        for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%Y%m%d"):
            mask = parsed.isna()
            if not mask.any():
                break
            parsed.loc[mask] = pd.to_datetime(values[mask], errors="coerce", format=fmt)
    return parsed


def deduplicate(raw: pd.DataFrame) -> pd.DataFrame:
    """同一 `listing_id` 只保留第一次出现；原始重复计数留给数据卡。"""
    frame = raw.copy()
    frame["_listed_at"] = parse_dates(frame["listed_at"])
    frame = frame.dropna(subset=["_listed_at"])
    frame = frame.drop_duplicates(subset="listing_id", keep="first")
    return frame.sort_values(["_listed_at", "listing_id"]).reset_index(drop=True)


def split_by_time(
    raw: pd.DataFrame,
    train_frac: float = 0.70,
    val_frac: float = 0.15,
) -> Splits:
    """按 listed_at 日期边界切约 70/15/15（3472/736/742）；同一天不跨 split。"""
    frame = deduplicate(raw)
    frame["_day"] = frame["_listed_at"].dt.normalize()
    counts = frame["_day"].value_counts().sort_index()
    cumulative = counts.cumsum()
    n = len(frame)
    dates = cumulative.index
    train_cut = dates[cumulative >= train_frac * n][0]
    val_cut = dates[cumulative >= (train_frac + val_frac) * n][0]
    if val_cut <= train_cut:
        val_cut = dates[dates > train_cut][0]
    train = frame[frame["_day"] <= train_cut]
    val = frame[(frame["_day"] > train_cut) & (frame["_day"] <= val_cut)]
    test = frame[frame["_day"] > val_cut]
    drop = ["_listed_at", "_day"]
    return Splits(
        train=train.drop(columns=drop).reset_index(drop=True),
        val=val.drop(columns=drop).reset_index(drop=True),
        test=test.drop(columns=drop).reset_index(drop=True),
    )
