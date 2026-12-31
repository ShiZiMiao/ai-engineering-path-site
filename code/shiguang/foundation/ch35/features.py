"""P1 特征契约：T1 只用商品属性，T2 加价差、卖家历史与标题一致性。

三条红线：
1. T1 不用 `listed_price`，也不用 `sold_price`/`sold_at`；
2. T2 不用 `risk_label`，价差只来自第 34 章冻结的基线参考价；
3. 任何编码/插补参数只在 train 上 fit，val 只 transform。
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from baseline import parse_price, prepare
from data import MODEL_BASE

CATEGORY_LEVELS = ("数码", "图书", "生活用品", "家具")
MODEL_LEVELS = tuple(sorted(MODEL_BASE))
CONDITION_RANK = {"七成新": 0, "八成新": 1, "九成新": 2, "全新": 3}
PRICE_UPPER = 100_000.0
GAP_UPPER = 3.0


def price_gap_ratio(listed_price: object, reference_price: float) -> float:
    """T2 价差：无效价/参考价缺失返回 NaN；比值截到 [0,3]。

    练习入口：把 `_gap_values` 里的调用换成 `practice.price_gap_ratio`。
    """
    price = parse_price(listed_price)
    if pd.isna(price) or price <= 0 or price >= PRICE_UPPER:
        return float("nan")
    if pd.isna(reference_price) or reference_price <= 0:
        return float("nan")
    return float(np.clip(price / reference_price, 0.0, GAP_UPPER))


def title_length(title: object) -> int:
    """标题长度；缺失返回 0。练习入口同 `price_gap_ratio`。"""
    return 0 if pd.isna(title) else len(str(title))


def _feature_names(task: str) -> tuple[str, ...]:
    names = [f"category_{level}" for level in CATEGORY_LEVELS]
    names.append("category_missing")
    names.extend(f"model_{level}" for level in MODEL_LEVELS)
    names.append("model_missing")
    names.extend(
        [
            "condition_ord",
            "usage_months",
            "has_box",
            "condition_missing",
            "usage_missing",
            "has_box_missing",
        ]
    )
    if task == "t2":
        names.extend(
            [
                "title_len",
                "title_missing",
                "title_model_match",
                "seller_tenure_days",
                "seller_hist_sales",
                "seller_tenure_missing",
                "seller_hist_missing",
                "price_gap_ratio",
                "price_missing",
                "price_invalid",
                "gap_missing",
                "missing_count",
            ]
        )
    return tuple(names)


T1_FEATURES = _feature_names("t1")
T2_FEATURES = _feature_names("t2")


@dataclass(frozen=True)
class FeatureStats:
    """只在 train 上 fit 的插补参数；val 只 transform。"""

    usage_median: float
    gap_median: float
    seller_tenure_median: float
    seller_hist_median: float


def _usage_median(frame: pd.DataFrame) -> float:
    values = frame["usage_clean"].dropna()
    return float(values.median()) if len(values) else 0.0


def _seller_median(frame: pd.DataFrame, column: str) -> float:
    values = pd.to_numeric(frame[column], errors="coerce").dropna()
    return float(values.median()) if len(values) else 0.0


def _gap_values(frame: pd.DataFrame, reference: np.ndarray) -> pd.Series:
    base = prepare(frame)
    ref = np.asarray(reference, dtype=float)
    if len(ref) != len(frame):
        raise ValueError("参考价长度与数据行数不一致")
    values = [
        price_gap_ratio(price, ref_value)
        for price, ref_value in zip(base["price_num"], ref, strict=True)
    ]
    return pd.Series(values, index=frame.index, dtype=float)


def fit_stats(
    frame: pd.DataFrame,
    task: str,
    reference: np.ndarray | None = None,
) -> FeatureStats:
    """用 train 计算插补中位数；T2 必须给参考价数组。"""
    base = prepare(frame)
    if task == "t2":
        if reference is None:
            raise ValueError("T2 需要基线参考价数组")
        gap = _gap_values(frame, reference)
        gap_median = float(gap.dropna().median()) if gap.notna().any() else 0.0
        return FeatureStats(
            usage_median=_usage_median(base),
            gap_median=gap_median,
            seller_tenure_median=_seller_median(base, "seller_tenure_days"),
            seller_hist_median=_seller_median(base, "seller_hist_sales"),
        )
    return FeatureStats(
        usage_median=_usage_median(base),
        gap_median=0.0,
        seller_tenure_median=0.0,
        seller_hist_median=0.0,
    )


def _one_hot(values: pd.Series, levels: tuple[str, ...], prefix: str) -> pd.DataFrame:
    """固定类别的 one-hot；空值落到 `prefix_missing`，保证 train/val 列一致。"""
    clean = values.fillna("__missing__")
    out = {f"{prefix}_{level}": (clean == level).astype(float) for level in levels}
    out[f"{prefix}_missing"] = (clean == "__missing__").astype(float)
    return pd.DataFrame(out, index=values.index)


def build_matrix(
    frame: pd.DataFrame,
    task: str,
    stats: FeatureStats,
    reference: np.ndarray | None = None,
) -> pd.DataFrame:
    """把一条挂牌变成设计矩阵；T1 只用商品属性，T2 加价差/卖家/标题。"""
    base = prepare(frame)
    parts = [
        _one_hot(base["category_clean"], CATEGORY_LEVELS, "category"),
        _one_hot(base["model_clean"], MODEL_LEVELS, "model"),
    ]

    condition = base["condition_clean"].map(CONDITION_RANK)
    usage = base["usage_clean"]
    box = base["has_box_clean"].map({"是": 1.0, "否": 0.0})
    out = pd.concat(parts, axis=1)
    out["condition_ord"] = condition.fillna(-1.0)
    out["usage_months"] = usage.fillna(stats.usage_median)
    out["has_box"] = box.fillna(0.0)
    out["condition_missing"] = condition.isna().astype(float)
    out["usage_missing"] = usage.isna().astype(float)
    out["has_box_missing"] = box.isna().astype(float)

    if task == "t2":
        if reference is None:
            raise ValueError("T2 需要基线参考价数组")
        ref = np.asarray(reference, dtype=float)
        if len(ref) != len(frame):
            raise ValueError("参考价长度与数据行数不一致")
        title = base["title"]
        title_len = title.map(title_length)
        model_match = [
            1.0 if (not pd.isna(model) and not pd.isna(text) and str(model) in str(text)) else 0.0
            for model, text in zip(base["model_clean"], title, strict=True)
        ]
        tenure = pd.to_numeric(base["seller_tenure_days"], errors="coerce")
        hist = pd.to_numeric(base["seller_hist_sales"], errors="coerce")
        gap = _gap_values(frame, ref)
        price_missing = base["price_num"].isna()
        price_invalid = base["price_num"].notna() & (
            (base["price_num"] <= 0) | (base["price_num"] >= PRICE_UPPER)
        )
        out["title_len"] = title_len.astype(float)
        out["title_missing"] = title.isna().astype(float)
        out["title_model_match"] = pd.Series(model_match, index=frame.index)
        out["seller_tenure_days"] = tenure.fillna(stats.seller_tenure_median)
        out["seller_hist_sales"] = hist.fillna(stats.seller_hist_median)
        out["seller_tenure_missing"] = tenure.isna().astype(float)
        out["seller_hist_missing"] = hist.isna().astype(float)
        out["price_gap_ratio"] = gap.fillna(stats.gap_median)
        out["price_missing"] = price_missing.astype(float)
        out["price_invalid"] = price_invalid.astype(float)
        out["gap_missing"] = gap.isna().astype(float)
        out["missing_count"] = (
            out["category_missing"]
            + out["model_missing"]
            + out["condition_missing"]
            + out["usage_missing"]
            + out["has_box_missing"]
            + out["title_missing"]
            + out["price_missing"]
            + out["price_invalid"]
        )

    columns = T1_FEATURES if task == "t1" else T2_FEATURES
    missing = [name for name in columns if name not in out.columns]
    if missing:
        raise ValueError(f"特征列缺失：{missing}")
    return out.loc[:, list(columns)]


def feature_audit() -> dict[str, tuple[str, ...]]:
    """给正文/测试用的字段清单；不读数据。"""
    return {"t1": T1_FEATURES, "t2": T2_FEATURES}
