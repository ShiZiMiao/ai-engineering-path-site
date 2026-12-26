"""读取第 20 章的订单表与商品表。"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).resolve().parent
ORDER_COLUMNS = ["order_id", "item_id", "quantity", "unit_price", "status"]


def read_text_csv(path: Path) -> pd.DataFrame:
    """先按文本读，避免 pandas 把脏列猜成不稳定的类型。"""
    if not path.exists():
        raise FileNotFoundError(f"找不到数据文件：{path}")
    return pd.read_csv(path, dtype=str, keep_default_na=False, na_values=[""])


def load_orders(path: Path | None = None) -> pd.DataFrame:
    """读订单表；列不全时给出可行动的错误。"""
    path = path or DATA_DIR / "orders.csv"
    df = read_text_csv(path)
    missing = [column for column in ORDER_COLUMNS if column not in df.columns]
    if missing:
        raise ValueError(f"订单表缺少列：{missing}")
    return df


def load_products(path: Path | None = None) -> pd.DataFrame:
    """读商品表；本章只要求 item_id 与 category。"""
    path = path or DATA_DIR / "products.csv"
    df = read_text_csv(path)
    missing = [column for column in ("item_id", "category") if column not in df.columns]
    if missing:
        raise ValueError(f"商品表缺少列：{missing}")
    return df


def describe_orders(df: pd.DataFrame) -> dict[str, object]:
    """给 inspect 用的原始快照，不做任何清洗。"""
    return {
        "rows": int(len(df)),
        "columns": list(df.columns),
        "dtypes": {column: str(dtype) for column, dtype in df.dtypes.items()},
        "missing": {column: int(df[column].isna().sum()) for column in df.columns},
        "duplicate_keys_raw": int(df.duplicated(subset=["order_id", "item_id"]).sum()),
        "status_counts_raw": {
            str(key): int(value) for key, value in df["status"].value_counts(dropna=False).items()
        },
    }
