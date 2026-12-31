"""第 28 章数据质量报告与基础清洗。

本模块只做数据质量与切分前的清洗；不建模、不评估模型。
"""

from __future__ import annotations

import pandas as pd

DATE_FORMATS = ("%Y-%m-%d", "%Y/%m/%d", "%Y年%m月%d日")
MISSING_COLUMNS = ("condition", "usage_months", "switch_type", "has_box", "listed_at")
CONDITION_VALUES = ("八成新", "九成新", "全新")
HAS_BOX_VALUES = ("是", "否")
SWITCH_VALUES = ("青轴", "红轴", "茶轴", "静音红轴")
CONDITION_ALIASES = {"9成新": "九成新"}
HAS_BOX_ALIASES = {"Y": "是", "N": "否"}


def parse_listed_at(values: pd.Series) -> pd.Series:
    """按三种教学格式解析上架日；解析不了记为 NaT，不猜日期。"""
    text = values.astype("string").str.strip()
    parsed = pd.Series(pd.NaT, index=values.index, dtype="datetime64[ns]")
    for fmt in DATE_FORMATS:
        mask = text.notna() & parsed.isna()
        if not mask.any():
            break
        parsed.loc[mask] = pd.to_datetime(text.loc[mask], format=fmt, errors="coerce")
    return parsed


def normalize_aliases(df: pd.DataFrame) -> pd.DataFrame:
    """统一业务键/成色/配件/轴体；未映射值保留并标记，不静默强转。"""
    out = df.copy()
    out["listing_id"] = out["listing_id"].astype("string").str.strip().str.upper()
    out["condition"] = out["condition"].replace(CONDITION_ALIASES)
    out["has_box"] = out["has_box"].replace(HAS_BOX_ALIASES)
    out["switch_type"] = out["switch_type"].astype("string").str.strip()
    out["condition_unmapped"] = out["condition"].notna() & ~out["condition"].isin(CONDITION_VALUES)
    out["has_box_unmapped"] = out["has_box"].notna() & ~out["has_box"].isin(HAS_BOX_VALUES)
    out["switch_type_unmapped"] = out["switch_type"].notna() & ~out["switch_type"].isin(
        SWITCH_VALUES
    )
    return out


def iqr_bounds(series: pd.Series) -> tuple[float, float]:
    """1.5×IQR 上下界；用于异常分诊，不直接删行。"""
    values = series.dropna().astype(float)
    if values.empty:
        return 0.0, 0.0
    q1 = float(values.quantile(0.25))
    q3 = float(values.quantile(0.75))
    iqr = q3 - q1
    return q1 - 1.5 * iqr, q3 + 1.5 * iqr


def flag_anomalies(df: pd.DataFrame) -> pd.DataFrame:
    """行级异常标志：价格/使用月数的 IQR 分诊 + 业务规则。"""
    out = df.copy()
    price_low, price_high = iqr_bounds(out["listed_price"])
    out["price_outlier"] = (
        (out["listed_price"] < 50)
        | (out["listed_price"] < price_low)
        | (out["listed_price"] > price_high)
    ).astype(bool)
    out["usage_outlier"] = (
        ((out["usage_months"] < 0) | (out["usage_months"] > 120)).fillna(False).astype(bool)
    )
    out["is_anomaly"] = out["price_outlier"] | out["usage_outlier"]
    return out


def quality_report(df: pd.DataFrame) -> dict[str, object]:
    """原始导出表的计数报告；不改表。"""
    report: dict[str, object] = {}
    report["raw_rows"] = int(len(df))
    keys = df["listing_id"].astype("string").str.strip().str.upper()
    report["unique_listing_id"] = int(keys.nunique())

    keyed = df.copy()
    keyed["listing_id"] = keys
    exact_dup = keyed.duplicated(keep="first")
    report["exact_duplicate_rows"] = int(exact_dup.sum())

    after_exact = keyed.drop_duplicates(keep="first")
    after_keys = after_exact["listing_id"]
    id_counts = after_keys.value_counts()
    conflict_keys = id_counts[id_counts > 1].index
    report["conflict_ids"] = int(len(conflict_keys))
    report["conflicting_rows"] = int(after_keys.isin(conflict_keys).sum())
    report["duplicate_id_rows"] = int(keys.duplicated(keep=False).sum())

    for col in MISSING_COLUMNS:
        report[f"missing_{col}"] = int(df[col].isna().sum())
    report["rows_with_any_missing"] = int(df[list(MISSING_COLUMNS)].isna().any(axis=1).sum())

    report["condition_alias"] = int((df["condition"] == "9成新").sum())
    report["has_box_alias"] = int(df["has_box"].isin(["Y", "N"]).sum())
    report["switch_type_space"] = int(
        df["switch_type"].astype("string").str.endswith(" ").fillna(False).sum()
    )
    report["date_non_iso"] = int(
        df["listed_at"].astype("string").str.contains("/|年", regex=True).fillna(False).sum()
    )

    alias_normalized = normalize_aliases(df)
    report["condition_unmapped"] = int(alias_normalized["condition_unmapped"].sum())
    report["has_box_unmapped"] = int(alias_normalized["has_box_unmapped"].sum())
    report["switch_type_unmapped"] = int(alias_normalized["switch_type_unmapped"].sum())

    anomalies = flag_anomalies(df)
    report["price_outlier"] = int(anomalies["price_outlier"].sum())
    report["usage_outlier"] = int(anomalies["usage_outlier"].sum())
    report["rows_with_anomaly"] = int(anomalies["is_anomaly"].sum())
    report["price_outlier_9999"] = int((df["listed_price"] == 9999).sum())
    report["price_outlier_9"] = int((df["listed_price"] == 9).sum())
    report["usage_outlier_negative"] = int((df["usage_months"] < 0).sum())
    report["usage_outlier_240"] = int((df["usage_months"] == 240).sum())

    report["title_empty"] = int(df["title"].isna().sum())
    report["sold_price_missing"] = int(df["sold_price"].isna().sum())

    parsed = parse_listed_at(df["listed_at"])
    report["listed_at_unparseable"] = int(parsed.isna().sum() - df["listed_at"].isna().sum())
    valid_dates = parsed.dropna()
    report["listed_at_min"] = valid_dates.min().strftime("%Y-%m-%d") if len(valid_dates) else ""
    report["listed_at_max"] = valid_dates.max().strftime("%Y-%m-%d") if len(valid_dates) else ""
    return report


def clean_for_modeling(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, object]]:
    """规范化键、去完全重复、排除标签缺失/同 ID 冲突/缺失日期，标记异常。"""
    out = df.copy()
    out["listing_id"] = out["listing_id"].astype("string").str.strip().str.upper()
    out = out.drop_duplicates(keep="first").copy()
    exact_duplicate_rows = int(len(df) - len(out))

    label_missing = out["sold_price"].isna()
    label_missing_rows = int(label_missing.sum())
    out = out.loc[~label_missing].copy()

    id_counts = out["listing_id"].value_counts()
    conflict_ids = set(id_counts[id_counts > 1].index)
    out["needs_review"] = out["listing_id"].isin(conflict_ids)
    conflict_rows = int(out["needs_review"].sum())
    out = out.loc[~out["needs_review"]].copy()

    out["listed_at_parsed"] = parse_listed_at(out["listed_at"])
    date_missing = int(out["listed_at_parsed"].isna().sum())
    out = out.loc[out["listed_at_parsed"].notna()].copy()
    out = normalize_aliases(out)
    out = flag_anomalies(out)

    report: dict[str, object] = {
        "clean_rows": int(len(out)),
        "excluded_exact_duplicate_rows": exact_duplicate_rows,
        "excluded_label_missing_rows": label_missing_rows,
        "excluded_conflict_rows": conflict_rows,
        "excluded_missing_date_rows": date_missing,
        "remaining_missing_condition": int(out["condition"].isna().sum()),
        "remaining_missing_usage_months": int(out["usage_months"].isna().sum()),
        "remaining_missing_switch_type": int(out["switch_type"].isna().sum()),
        "remaining_missing_has_box": int(out["has_box"].isna().sum()),
        "unmapped_condition": int(out["condition_unmapped"].sum()),
        "unmapped_has_box": int(out["has_box_unmapped"].sum()),
        "unmapped_switch_type": int(out["switch_type_unmapped"].sum()),
        "anomaly_rows": int(out["is_anomaly"].sum()),
        "price_outlier_rows": int(out["price_outlier"].sum()),
        "usage_outlier_rows": int(out["usage_outlier"].sum()),
        "clean_date_min": out["listed_at_parsed"].min().strftime("%Y-%m-%d"),
        "clean_date_max": out["listed_at_parsed"].max().strftime("%Y-%m-%d"),
    }
    return out, report


def time_split(
    df: pd.DataFrame,
    train_frac: float = 0.6,
    val_frac: float = 0.2,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """按日期切分；同一天不跨集，返回 train/val/test。"""
    if "listed_at_parsed" not in df.columns:
        raise ValueError("先调用 clean_for_modeling，得到 listed_at_parsed")
    out = df.sort_values("listed_at_parsed").reset_index(drop=True)
    date_counts = out.groupby("listed_at_parsed", sort=True).size()
    n_rows = len(out)
    train_target = int(round(n_rows * train_frac))
    val_target = int(round(n_rows * val_frac))

    train_dates: list[pd.Timestamp] = []
    val_dates: list[pd.Timestamp] = []
    cumulative = 0
    for date, count in date_counts.items():
        if cumulative < train_target:
            train_dates.append(date)
        elif cumulative < train_target + val_target:
            val_dates.append(date)
        else:
            break
        cumulative += int(count)

    train = out.loc[out["listed_at_parsed"].isin(train_dates)].copy()
    val = out.loc[out["listed_at_parsed"].isin(val_dates)].copy()
    test = out.loc[~out["listed_at_parsed"].isin(train_dates + val_dates)].copy()
    if train.empty or val.empty or test.empty:
        raise ValueError(
            f"切分后有空集：train={len(train)} val={len(val)} test={len(test)}；"
            "检查日期范围或调整比例"
        )
    return train, val, test


def split_report(train: pd.DataFrame, val: pd.DataFrame, test: pd.DataFrame) -> dict[str, object]:
    return {
        "train_rows": int(len(train)),
        "val_rows": int(len(val)),
        "test_rows": int(len(test)),
        "train_date_max": train["listed_at_parsed"].max().strftime("%Y-%m-%d"),
        "val_date_min": val["listed_at_parsed"].min().strftime("%Y-%m-%d"),
        "val_date_max": val["listed_at_parsed"].max().strftime("%Y-%m-%d"),
        "test_date_min": test["listed_at_parsed"].min().strftime("%Y-%m-%d"),
        "time_order_ok": bool(
            train["listed_at_parsed"].max() <= val["listed_at_parsed"].min()
            and val["listed_at_parsed"].max() <= test["listed_at_parsed"].min()
        ),
    }


if __name__ == "__main__":
    from data import make_listings

    raw = make_listings()
    for key, value in quality_report(raw).items():
        print(f"{key}: {value}")
    cleaned, clean_report = clean_for_modeling(raw)
    print("---")
    for key, value in clean_report.items():
        print(f"{key}: {value}")
    tr, va, te = time_split(cleaned)
    print("---")
    for key, value in split_report(tr, va, te).items():
        print(f"{key}: {value}")
