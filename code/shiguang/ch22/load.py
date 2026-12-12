"""读取并重建第 20/21 章的订单宽表。

本章只做分析需要的最小清洗；完整清洗口径见第 20 章。
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import pandas as pd

LOGGER = logging.getLogger(__name__)
DATA_DIR = Path(__file__).resolve().parent


def _clean_key(series: pd.Series) -> pd.Series:
    """去掉首尾空格并统一大写，避免同一个编号被拆成两行。"""
    return series.astype(str).str.strip().str.upper()


def _clean_status(series: pd.Series) -> pd.Series:
    """去掉首尾空格；缺失状态清洗为“未知”，不并入取消/退款。"""
    return series.fillna("未知").astype(str).str.strip()


def read_orders(path: Path = DATA_DIR / "orders.csv") -> pd.DataFrame:
    """读取原始订单 CSV；保留 60 行，不做去重。"""
    return pd.read_csv(path, encoding="utf-8-sig")


def clean_orders(raw: pd.DataFrame) -> pd.DataFrame:
    """清洗键、状态、数量和单价，按业务键去重。"""
    orders = raw.copy()
    orders["order_id"] = _clean_key(orders["order_id"])
    orders["item_id"] = _clean_key(orders["item_id"])
    orders["status"] = _clean_status(orders["status"])
    orders["quantity"] = pd.to_numeric(
        orders["quantity"].astype(str).str.replace("件", "", regex=False).str.strip(),
        errors="coerce",
    )
    orders["unit_price"] = pd.to_numeric(
        orders["unit_price"].astype(str).str.replace("¥", "", regex=False).str.strip(),
        errors="coerce",
    )
    orders = orders.drop_duplicates(subset=["order_id", "item_id"], keep="first")
    return orders.reset_index(drop=True)


def load_products(path: Path = DATA_DIR / "products.csv") -> pd.DataFrame:
    """读取商品表；本章只用 item_id 与 category。"""
    products = pd.read_csv(path, encoding="utf-8-sig")
    products["item_id"] = _clean_key(products["item_id"])
    return products


def build_lines(orders: pd.DataFrame, products: pd.DataFrame) -> pd.DataFrame:
    """把订单明细与商品品类接起来，派生 amount；未匹配保留。"""
    lines = orders.merge(products, on="item_id", how="left", validate="many_to_one")
    lines["category"] = lines["category"].fillna("未匹配")
    lines["amount"] = lines["quantity"] * lines["unit_price"]
    columns = [
        "order_id",
        "item_id",
        "quantity",
        "unit_price",
        "status",
        "category",
        "title",
        "amount",
    ]
    return lines.loc[:, columns]


def count_report(
    raw: pd.DataFrame,
    orders: pd.DataFrame,
    products: pd.DataFrame,
    lines: pd.DataFrame,
) -> dict[str, Any]:
    """返回本章固定口径的计数与成交额。"""
    completed = lines["status"].eq("已完成") & lines["amount"].notna()
    return {
        "raw_rows": len(raw),
        "clean_rows": len(orders),
        "duplicate_rows": len(raw) - len(orders),
        "orders": int(orders["order_id"].nunique()),
        "products": len(products),
        "missing_amount_rows": int(lines["amount"].isna().sum()),
        "unmatched_rows": int(lines["category"].eq("未匹配").sum()),
        "amount_lines": int(completed.sum()),
        "gmv": float(lines.loc[completed, "amount"].sum()),
        "unknown_status": int(lines["status"].eq("未知").sum()),
    }


def assert_expected_counts(report: dict[str, Any]) -> None:
    """把任务书冻结的数字写死在检查里；不一致就停下，不猜。"""
    expected = {
        "raw_rows": 60,
        "clean_rows": 56,
        "duplicate_rows": 4,
        "orders": 44,
        "products": 8,
        "missing_amount_rows": 5,
        "unmatched_rows": 2,
        "amount_lines": 39,
        "gmv": 8060.0,
        "unknown_status": 2,
    }
    for key, value in expected.items():
        actual = report[key]
        if actual != value:
            raise ValueError(f"{key} 期望 {value}，实际 {actual}")


def load_dataset(
    orders_path: Path = DATA_DIR / "orders.csv",
    products_path: Path = DATA_DIR / "products.csv",
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """端到端加载：原始 CSV → 56 行宽表 + 计数报告。"""
    raw = read_orders(orders_path)
    orders = clean_orders(raw)
    products = load_products(products_path)
    lines = build_lines(orders, products)
    report = count_report(raw, orders, products, lines)
    LOGGER.info("loaded %s rows; amount_lines=%s", len(lines), report["amount_lines"])
    return lines, report
