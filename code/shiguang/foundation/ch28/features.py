"""第 28 章特征工程：缺失处理、类别/时间/文本特征与缩放。"""

from __future__ import annotations

import pandas as pd

CONDITION_ORDER = {"八成新": 0, "九成新": 1, "全新": 2}
TIME_START = pd.Timestamp("2024-01-01")
SCALE_COLUMNS = ("listed_price", "usage_months", "days_since_start", "title_len")
TEXT_KEYWORDS = {
    "title_has_box": ("箱说", "包装"),
    "title_has_limited": ("限量", "配色"),
    "title_has_keycap": ("键帽",),
}


def fit_imputer(train: pd.DataFrame) -> dict[str, object]:
    """只用训练集算插补参数；验证/测试集不参与。"""
    return {
        "usage_months_median": float(train["usage_months"].median()),
        "condition_mode": str(train["condition"].mode().iloc[0]),
        "switch_type_mode": str(train["switch_type"].mode().iloc[0]),
        "has_box_mode": str(train["has_box"].mode().iloc[0]),
    }


def transform_missing(df: pd.DataFrame, params: dict[str, object]) -> pd.DataFrame:
    """先留缺失指示列，再按训练集参数填补；标签/日期不填。"""
    out = df.copy()
    for col in ("condition", "switch_type", "has_box", "usage_months"):
        out[f"{col}_missing"] = out[col].isna().astype(int)
    out["condition"] = out["condition"].fillna(str(params["condition_mode"]))
    out["switch_type"] = out["switch_type"].fillna(str(params["switch_type_mode"]))
    out["has_box"] = out["has_box"].fillna(str(params["has_box_mode"]))
    out["usage_months"] = out["usage_months"].fillna(float(params["usage_months_median"]))
    return out


def fit_encoder(train: pd.DataFrame) -> dict[str, object]:
    """记录训练集见过的类别，供验证/测试集对齐列。"""
    return {
        "switch_levels": sorted(train["switch_type"].dropna().unique().tolist()),
        "condition_order": dict(CONDITION_ORDER),
    }


def _text_features(df: pd.DataFrame) -> pd.DataFrame:
    title = df["title"].fillna("").astype("string")
    out = pd.DataFrame(index=df.index)
    out["title_len"] = title.str.len().astype(float)
    for name, words in TEXT_KEYWORDS.items():
        pattern = "|".join(words)
        out[name] = title.str.contains(pattern, regex=True).astype(int)
    out["title_digit_count"] = title.str.count(r"\d").astype(float)
    return out


def transform_features(df: pd.DataFrame, encoder: dict[str, object]) -> pd.DataFrame:
    """输入已补缺失的表；输出数值特征（未缩放）。"""
    out = pd.DataFrame(index=df.index)
    out["listed_price"] = df["listed_price"].astype(float)
    out["usage_months"] = df["usage_months"].astype(float)
    out["usage_months_missing"] = df["usage_months_missing"].astype(float)
    out["condition_ord"] = df["condition"].map(CONDITION_ORDER).astype(float)
    out["condition_missing"] = df["condition_missing"].astype(float)
    out["has_box"] = df["has_box"].map({"是": 1.0, "否": 0.0})
    out["has_box_missing"] = df["has_box_missing"].astype(float)
    out["switch_type_missing"] = df["switch_type_missing"].astype(float)

    levels = list(encoder["switch_levels"])
    dummies = pd.get_dummies(df["switch_type"], prefix="switch", dtype=float)
    dummies = dummies.reindex(columns=[f"switch_{level}" for level in levels], fill_value=0.0)
    out = pd.concat([out, dummies], axis=1)
    out["switch_type_unseen"] = (~df["switch_type"].isin(levels)).astype(float)

    dates = pd.to_datetime(df["listed_at_parsed"])
    out["listed_month"] = dates.dt.month.astype(float)
    out["listed_weekday"] = dates.dt.weekday.astype(float)
    out["days_since_start"] = (dates - TIME_START).dt.days.astype(float)
    out = pd.concat([out, _text_features(df)], axis=1)

    if out.isna().any().any():
        bad = out.columns[out.isna().any()].tolist()
        raise ValueError(f"特征仍有缺失，先检查：{bad}")
    return out


def fit_minmax(X: pd.DataFrame) -> dict[str, tuple[float, float]]:
    """只在训练集上算 min/max；常数列给一个安全区间。"""
    params: dict[str, tuple[float, float]] = {}
    for col in SCALE_COLUMNS:
        low = float(X[col].min())
        high = float(X[col].max())
        params[col] = (low, high if high > low else low + 1.0)
    return params


def apply_minmax(X: pd.DataFrame, params: dict[str, tuple[float, float]]) -> pd.DataFrame:
    out = X.copy()
    for col, (low, high) in params.items():
        out[col] = (out[col] - low) / (high - low)
    return out


def fit_features(train: pd.DataFrame) -> dict[str, object]:
    """训练集上拟合插补、编码与缩放；返回可复用的参数字典。"""
    imputer = fit_imputer(train)
    filled = transform_missing(train, imputer)
    encoder = fit_encoder(filled)
    raw = transform_features(filled, encoder)
    return {"imputer": imputer, "encoder": encoder, "scale": fit_minmax(raw)}


def apply_features(df: pd.DataFrame, params: dict[str, object]) -> pd.DataFrame:
    """用训练集参数变换任意 split；不重新拟合。"""
    filled = transform_missing(df, params["imputer"])
    raw = transform_features(filled, params["encoder"])
    return apply_minmax(raw, params["scale"])
