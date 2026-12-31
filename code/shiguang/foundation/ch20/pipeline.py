"""端到端清洗管线：读入 -> 清洗 -> 合并商品 -> 按品类汇总。"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from clean import clean_orders
from load import load_orders, load_products
from merge_demo import attach_products, count_unmatched, summarize_by_category

EXPORTS_DIR = Path(__file__).resolve().parent / "exports"


def run_pipeline(
    orders_path: Path | None = None,
    products_path: Path | None = None,
    out_dir: Path | str | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict[str, int]]:
    """跑完整管线，返回清洗表、合并表、品类汇总和计数报告。"""
    raw = load_orders(orders_path)
    clean, report = clean_orders(raw)
    products = load_products(products_path)
    merged = attach_products(clean, products)
    report["unmatched_item_rows"] = count_unmatched(merged)
    summary = summarize_by_category(merged)

    target = Path(out_dir) if out_dir is not None else EXPORTS_DIR
    target.mkdir(parents=True, exist_ok=True)
    clean.to_csv(target / "clean_orders.csv", index=False, encoding="utf-8-sig")
    summary.to_csv(target / "summary_by_category.csv", index=False, encoding="utf-8-sig")

    return clean, merged, summary, report
