"""数据检查：`validate_cases` 查生成器不变量；`check_data` 在固定 test 上查数据性质与审计模型。"""

from __future__ import annotations

import pandas as pd

from data import (
    BASE_RATES,
    FEATURE_COLUMNS,
    GROUP_SIZES,
    LABEL,
    N_CASES,
    SPLIT_SEED,
    TABLE_COLUMNS,
)
from metrics import group_report
from split import split_cases


def validate_cases(df: pd.DataFrame) -> None:
    assert len(df) == N_CASES
    assert df["case_id"].is_unique
    assert list(df.columns) == list(TABLE_COLUMNS)
    assert df["seller_group"].value_counts().to_dict() == GROUP_SIZES
    for group in GROUP_SIZES:
        sub = df[df["seller_group"] == group]
        assert abs(sub[LABEL].mean() - BASE_RATES[group]) < 1e-12
    assert df[list(FEATURE_COLUMNS)].notna().all().all()
    assert df["desc_score"].between(0.0, 100.0).all()
    assert df["price_gap"].between(-100.0, 150.0).all()
    assert df["title_len"].between(5, 60).all()
    assert df["seller_tenure_days"].between(0, 900).all()
    assert set(df[LABEL].unique()) == {0, 1}
    med = df.groupby("seller_group")["seller_tenure_days"].median()
    assert med["甲"] - med["乙"] > 180, "代理字段与分组没有可测关联"


def check_data(
    df: pd.DataFrame,
    *,
    split_seed: int = SPLIT_SEED,
    threshold: float = 0.5,
) -> dict[str, float | int | dict[str, int]]:
    """数据不变量 + 固定留出集上的实际审计模型差异。"""
    validate_cases(df)
    med = df.groupby("seller_group")["seller_tenure_days"].median()
    tenure_gap = float(med["甲"] - med["乙"])
    splits = split_cases(df, split_seed)

    from audit import fit_scores

    _, scores = fit_scores(splits.train, splits.test)
    pred = (scores >= threshold).astype(int)
    report = group_report(splits.test, pred).set_index("group")
    gaps = {
        "selection": abs(
            float(report.loc["乙", "selection_rate"] - report.loc["甲", "selection_rate"])
        ),
        "tpr": abs(float(report.loc["乙", "tpr"] - report.loc["甲", "tpr"])),
        "fpr": abs(float(report.loc["乙", "fpr"] - report.loc["甲", "fpr"])),
    }
    metric_gap = max(gaps.values())
    assert metric_gap > 0.05, "固定留出集上的分组指标差异不可见"
    return {
        "group_sizes": {str(k): int(v) for k, v in GROUP_SIZES.items()},
        "base_rates": {str(k): float(v) for k, v in BASE_RATES.items()},
        "tenure_median_gap": tenure_gap,
        "model_metric_gap": metric_gap,
        "test_n": len(splits.test),
    }
