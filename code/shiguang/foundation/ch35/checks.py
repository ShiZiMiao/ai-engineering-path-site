"""数据与切分检查：原始表不变量、时间切分与基线冒烟；计数输出在 `main.py features`。

`validate_raw` 对完整原始表（含 test 行）做完整性断言，只统计计数，
不建 test 特征、不参与模型训练/选型/评估。
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from baseline import (
    evaluate_price,
    evaluate_risk,
    fit_price_baseline,
    prepare,
    score_risk,
)
from data import (
    END_DATE,
    N_ROWS,
    N_UNIQUE,
    START_DATE,
    TABLE_COLUMNS,
)
from metrics import mae
from split import parse_dates, split_by_time


def validate_raw(df: pd.DataFrame) -> dict[str, float | int]:
    assert len(df) == N_ROWS, f"行数应为 {N_ROWS}"
    assert list(df.columns) == list(TABLE_COLUMNS), "列顺序/列名与案例圣经 §6.14 不一致"
    assert df["listing_id"].nunique() == N_UNIQUE, "唯一 listing_id 数不符"
    assert df["listing_id"].notna().all()

    sold = df["sold_price"].notna()
    assert 0.30 <= sold.mean() <= 0.40, "已成交比例超出 30–40%"
    assert (df.loc[sold, "sold_at"].notna()).all(), "已成交行缺 sold_at"
    assert (df.loc[~sold, "sold_at"].isna()).all(), "未成交行不应有 sold_at"
    listed = parse_dates(df["listed_at"])
    sold_at = parse_dates(df["sold_at"])
    assert listed.notna().all(), "listed_at 存在无法解析的值"
    assert listed.min() >= START_DATE, "listed_at 早于教学窗口"
    assert listed.max() <= END_DATE, "listed_at 晚于教学窗口"
    assert (sold_at[sold] >= listed[sold]).all(), "sold_at 早于 listed_at"

    price_text = df["listed_price"].map(lambda value: str(value).strip())
    assert price_text.str.contains(",", regex=False).sum() >= 1, "缺少千分位价格文本"
    assert int(df.duplicated().sum()) == 40, "完全重复应为 40 行"
    duplicated = df[df.duplicated(subset="listing_id", keep=False)]
    conflict_groups = sum(
        1 for _, group in duplicated.groupby("listing_id") if len(group.drop_duplicates()) > 1
    )
    assert conflict_groups == 10, "同 ID 冲突应为 10 组"

    risk_rate = float(df["risk_label"].mean())
    assert 0.04 <= risk_rate <= 0.06, "risk_label 基率超出 4–6%"
    assert set(df["risk_label"].unique()) == {0, 1}
    assert df["seller_tenure_days"].between(0, 2_000).all()
    assert df["seller_hist_sales"].between(0, 100).all()
    return {
        "rows": len(df),
        "unique_ids": int(df["listing_id"].nunique()),
        "duplicate_rows": int(len(df) - df["listing_id"].nunique()),
        "sold_rows": int(sold.sum()),
        "sold_rate": float(sold.mean()),
        "risk_rows": int(df["risk_label"].sum()),
        "risk_rate": risk_rate,
    }


def check_data(df: pd.DataFrame) -> dict[str, float | int | dict[str, int]]:
    """数据不变量 + 时间切分 + 基线冒烟；不碰 test 调参。"""
    info = validate_raw(df)
    splits = split_by_time(df)
    assert len(splits.train) > len(splits.val) > 0
    assert len(splits.train) > len(splits.test) > 0
    ids = [
        set(splits.train["listing_id"]),
        set(splits.val["listing_id"]),
        set(splits.test["listing_id"]),
    ]
    assert not (ids[0] & ids[1]) and not (ids[0] & ids[2]) and not (ids[1] & ids[2])

    baseline = fit_price_baseline(splits.train)
    val = prepare(splits.val)
    predictions = baseline.predict(val)
    assert pd.notna(predictions).all(), "基线预测出现 NaN"
    price_metrics = evaluate_price(splits.val, predictions)
    train_prepared = prepare(splits.train)
    naive = float(train_prepared["sold_price_num"].median())
    val_sold = val[val["sold_price_num"].notna()]
    naive_mae = mae(
        val_sold["sold_price_num"],
        np.full(len(val_sold), naive, dtype=float),
    )
    assert price_metrics["mae"] <= naive_mae, "分层基线没有赢全局中位数"

    risk_scores = score_risk(val, baseline)
    risk_metrics = evaluate_risk(splits.val, risk_scores)
    assert pd.notna(risk_metrics["recall_at_capacity"]), "风险基线 Recall 为 NaN"
    assert pd.notna(risk_metrics["average_precision"]), "风险基线 AP 为 NaN"
    sizes = {
        "train": len(splits.train),
        "val": len(splits.val),
        "test": len(splits.test),
    }
    return {
        **info,
        "split_sizes": sizes,
        "baseline_mae": float(price_metrics["mae"]),
        "naive_mae": float(naive_mae),
        "risk_recall_at_5pct": float(risk_metrics["recall_at_capacity"]),
        "risk_base_rate": float(risk_metrics["base_rate"]),
    }
