"""第 24 章：读取订单/商品样本，做最小清洗并按订单级、明细级计数。"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parent
ORDERS_CSV = ROOT / "orders.csv"
PRODUCTS_CSV = ROOT / "products.csv"

ORDER_STATUS = ["已完成", "已取消", "退款中", "未知"]
CATEGORIES = ["数码", "家具", "生活用品", "图书", "未匹配"]

LOGGER = logging.getLogger(__name__)


def _clean_key(series: pd.Series) -> pd.Series:
    """去掉首尾空格并统一大写，避免同一个编号被拆成两行。"""
    return series.astype(str).str.strip().str.upper()


def _clean_status(series: pd.Series) -> pd.Series:
    """去掉首尾空格；缺失状态清洗为“未知”，不并入取消/退款。"""
    return series.fillna("未知").astype(str).str.strip()


def read_orders(path: Path = ORDERS_CSV) -> pd.DataFrame:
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


def load_products(path: Path = PRODUCTS_CSV) -> pd.DataFrame:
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


def _status_counts(series: pd.Series) -> dict[str, int]:
    """按固定顺序返回状态计数；缺失状态已在清洗时填成“未知”。"""
    counts = series.value_counts().to_dict()
    return {status: int(counts.get(status, 0)) for status in ORDER_STATUS}


def _two_by_two(lines: pd.DataFrame) -> dict[str, int]:
    """状态×品类 2×2；非数码含未匹配，另给排除未匹配的对照。"""
    digital = lines["category"].eq("数码")
    completed = lines["status"].eq("已完成")
    digital_completed = int((digital & completed).sum())
    digital_not = int((digital & ~completed).sum())
    non_digital_completed = int((~digital & completed).sum())
    non_digital_not = int((~digital & ~completed).sum())
    matched = lines["category"].ne("未匹配")
    matched_non_digital = ~digital & matched
    return {
        "digital_completed": digital_completed,
        "digital_not": digital_not,
        "digital_total": digital_completed + digital_not,
        "non_digital_completed": non_digital_completed,
        "non_digital_not": non_digital_not,
        "non_digital_total": non_digital_completed + non_digital_not,
        "total_completed": digital_completed + non_digital_completed,
        "total_not": digital_not + non_digital_not,
        "total": len(lines),
        "matched_non_digital_completed": int((matched_non_digital & completed).sum()),
        "matched_non_digital_total": int(matched_non_digital.sum()),
    }


def _order_structure(orders: pd.DataFrame, lines: pd.DataFrame) -> dict[str, int]:
    """订单级结构：44=32+12，56=44+12；12 个双明细订单都已完成。"""
    order_status = orders.drop_duplicates("order_id").set_index("order_id")["status"]
    completed_ids = set(order_status[order_status.eq("已完成")].index)
    line_counts = lines.groupby("order_id").size()
    double_line_all = int((line_counts == 2).sum())
    double_line_completed = int(
        sum(
            1 for order_id, count in line_counts.items() if count == 2 and order_id in completed_ids
        )
    )
    completed_orders = int(order_status.eq("已完成").sum())
    completed_lines = int(lines["status"].eq("已完成").sum())
    return {
        "orders": len(order_status),
        "completed_orders": completed_orders,
        "completed_lines": completed_lines,
        "double_line_orders": double_line_all,
        "double_line_completed": double_line_completed,
        "extra_completed_lines": completed_lines - completed_orders,
        "lines": len(lines),
    }


def amount_summary(lines: pd.DataFrame) -> dict[str, float]:
    """39 行金额的汇总；同时给样本/总体标准差，正文按样本标准差讲。"""
    completed = lines["status"].eq("已完成") & lines["amount"].notna()
    amounts = lines.loc[completed, "amount"].astype(float)
    q1 = float(amounts.quantile(0.25))
    q3 = float(amounts.quantile(0.75))
    return {
        "n": float(len(amounts)),
        "sum": float(amounts.sum()),
        "mean": float(amounts.mean()),
        "median": float(amounts.median()),
        "q1": q1,
        "q3": q3,
        "iqr": q3 - q1,
        "std_sample": float(amounts.std(ddof=1)),
        "std_pop": float(amounts.std(ddof=0)),
    }


def count_report(
    raw: pd.DataFrame,
    orders: pd.DataFrame,
    products: pd.DataFrame,
    lines: pd.DataFrame,
) -> dict[str, Any]:
    """返回本章固定口径的计数、两种完成率与 2×2。"""
    order_status = _status_counts(orders.drop_duplicates("order_id")["status"])
    line_status = _status_counts(lines["status"])
    structure = _order_structure(orders, lines)
    two_by_two = _two_by_two(lines)
    summary = amount_summary(lines)
    category_counts = lines["category"].value_counts().to_dict()
    return {
        "raw_rows": len(raw),
        "clean_rows": len(orders),
        "duplicate_rows": len(raw) - len(orders),
        "orders": len(orders["order_id"].unique()),
        "products": len(products),
        "amount_lines": int(summary["n"]),
        "missing_amount_completed": int(structure["completed_lines"] - summary["n"]),
        "gmv": float(summary["sum"]),
        "amount_line_share": float(summary["n"] / len(lines)),
        "order_status": order_status,
        "line_status": line_status,
        "category_counts": {name: int(category_counts.get(name, 0)) for name in CATEGORIES},
        "two_by_two": two_by_two,
        "order_structure": structure,
        "amount": summary,
        "order_completed_rate": structure["completed_orders"] / structure["orders"],
        "line_completed_rate": structure["completed_lines"] / structure["lines"],
    }


def assert_expected_counts(report: dict[str, Any]) -> None:
    """把任务书冻结的数字写死在检查里；不一致就停下，不猜。"""
    expected = {
        "raw_rows": 60,
        "clean_rows": 56,
        "duplicate_rows": 4,
        "orders": 44,
        "products": 8,
        "amount_lines": 39,
        "missing_amount_completed": 5,
        "gmv": 8060.0,
    }
    for key, value in expected.items():
        actual = report[key]
        if actual != value:
            raise ValueError(f"{key} 期望 {value}，实际 {actual}")
    structure = report["order_structure"]
    if structure != {
        "orders": 44,
        "completed_orders": 32,
        "completed_lines": 44,
        "double_line_orders": 12,
        "double_line_completed": 12,
        "extra_completed_lines": 12,
        "lines": 56,
    }:
        raise ValueError(f"订单结构不符合冻结口径：{structure}")
    if report["two_by_two"] != {
        "digital_completed": 16,
        "digital_not": 4,
        "digital_total": 20,
        "non_digital_completed": 28,
        "non_digital_not": 8,
        "non_digital_total": 36,
        "total_completed": 44,
        "total_not": 12,
        "total": 56,
        "matched_non_digital_completed": 26,
        "matched_non_digital_total": 34,
    }:
        raise ValueError(f"2×2 不符合冻结口径：{report['two_by_two']}")


def load_dataset(
    orders_path: Path = ORDERS_CSV,
    products_path: Path = PRODUCTS_CSV,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """端到端加载：原始 CSV → 56 行宽表 + 计数报告。"""
    raw = read_orders(orders_path)
    orders = clean_orders(raw)
    products = load_products(products_path)
    lines = build_lines(orders, products)
    report = count_report(raw, orders, products, lines)
    assert_expected_counts(report)
    LOGGER.info(
        "loaded raw=%s clean=%s orders=%s amount_lines=%s",
        report["raw_rows"],
        report["clean_rows"],
        report["orders"],
        report["amount_lines"],
    )
    return lines, report
