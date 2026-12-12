"""merge 对照与品类汇总。"""

from __future__ import annotations

import pandas as pd

PRODUCT_COLUMNS = ["item_id", "category"]


def normalize_product_keys(products: pd.DataFrame) -> pd.DataFrame:
    """商品表的键也去空格、转大写，并统一成 pandas 的 string 类型。"""
    out = products[PRODUCT_COLUMNS].copy()
    out["item_id"] = out["item_id"].astype("string").str.strip().str.upper()
    return out


def attach_products(orders: pd.DataFrame, products: pd.DataFrame) -> pd.DataFrame:
    """左连接商品表，保留全部订单行，并用 _merge 标出来源。"""
    return orders.merge(
        normalize_product_keys(products),
        on="item_id",
        how="left",
        validate="many_to_one",
        indicator=True,
    )


def compare_inner_left(
    orders: pd.DataFrame, products: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """同一份订单，inner 只留匹配行；left 保留未匹配行。"""
    inner = orders.merge(
        normalize_product_keys(products),
        on="item_id",
        how="inner",
        validate="many_to_one",
    )
    left = attach_products(orders, products)
    return inner, left


def count_unmatched(merged: pd.DataFrame) -> int:
    """left merge 后有多少行没有匹配到商品。"""
    return int((merged["_merge"] == "left_only").sum())


def summarize_by_category(merged: pd.DataFrame) -> pd.DataFrame:
    """按品类汇总：行数、订单数、成交额、行数占比。

    - 成交额只算 status == "已完成" 且金额非空的行；
    - 未匹配商品单列“未匹配”；
    - line_share 的分母是清洗后全部明细行，不是只算成交行。
    """
    out = merged.copy()
    out["category"] = out["category"].fillna("未匹配")
    out["gmv_amount"] = out["amount"].where(out["status"] == "已完成", 0.0)

    summary = (
        out.groupby("category", dropna=False)
        .agg(
            lines=("order_id", "size"),
            orders=("order_id", "nunique"),
            gmv=("gmv_amount", "sum"),
        )
        .reset_index()
    )
    summary["line_share"] = summary["lines"] / len(out)
    return summary.sort_values(["gmv", "category"], ascending=[False, True]).reset_index(drop=True)
