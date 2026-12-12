"""清洗订单表：键规范化、去重、类型转换、缺失标记。"""

from __future__ import annotations

import pandas as pd

BUSINESS_KEY = ["order_id", "item_id"]
STATUS_UNKNOWN = "未知"


def normalize_keys(df: pd.DataFrame) -> pd.DataFrame:
    """去掉键的空格，把商品编号统一成大写；状态也去空格。"""
    out = df.copy()
    out["order_id"] = out["order_id"].astype("string").str.strip()
    out["item_id"] = out["item_id"].astype("string").str.strip().str.upper()
    out["status"] = out["status"].astype("string").str.strip()
    return out


def parse_money(series: pd.Series) -> pd.Series:
    """去掉人民币符号和千分位逗号，再转成浮点数；非法值变 NaN。"""
    text = (
        series.astype("string")
        .str.replace("¥", "", regex=False)
        .str.replace(",", "", regex=False)
        .str.strip()
    )
    return pd.to_numeric(text, errors="coerce").astype("float64")


def parse_quantity(series: pd.Series) -> pd.Series:
    """去掉“件”字，再转成浮点数；缺失保持 NaN。"""
    text = series.astype("string").str.replace("件", "", regex=False).str.strip()
    return pd.to_numeric(text, errors="coerce").astype("float64")


def clean_orders(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, int]]:
    """按业务键去重、转类型、补状态、算金额；缺失行保留。"""
    out = normalize_keys(df)
    duplicate_rows = int(out.duplicated(subset=BUSINESS_KEY, keep="first").sum())
    out = out.drop_duplicates(subset=BUSINESS_KEY, keep="first").reset_index(drop=True)
    out["unit_price"] = parse_money(out["unit_price"])
    out["quantity"] = parse_quantity(out["quantity"])
    out["status"] = out["status"].fillna(STATUS_UNKNOWN)
    out["amount"] = out["quantity"] * out["unit_price"]

    report = {
        "raw_rows": int(len(df)),
        "duplicate_rows": duplicate_rows,
        "clean_rows": int(len(out)),
        "missing_price_or_quantity": int((out["unit_price"].isna() | out["quantity"].isna()).sum()),
        "unknown_status": int((out["status"] == STATUS_UNKNOWN).sum()),
    }
    return out, report
