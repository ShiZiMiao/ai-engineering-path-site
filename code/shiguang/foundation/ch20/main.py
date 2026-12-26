"""ch20 命令行入口：inspect / clean / group / merge / pipeline。"""

from __future__ import annotations

import argparse
import logging

from clean import clean_orders, normalize_keys
from group import summarize_by_status
from load import load_orders, load_products
from merge_demo import compare_inner_left
from pipeline import EXPORTS_DIR, run_pipeline

LOGGER = logging.getLogger("ch20")


def inspect() -> None:
    """看原始表：形状、列、类型、缺失、重复、状态分布。"""
    raw = load_orders()
    normalized = normalize_keys(raw)
    print("shape =", raw.shape)
    print("columns =", list(raw.columns))
    print("dtypes =")
    print(raw.dtypes.to_string())
    print("missing_raw =", raw.isna().sum().to_dict())
    print("duplicate_keys_raw =", int(raw.duplicated(subset=["order_id", "item_id"]).sum()))
    print(
        "duplicate_keys_normalized =",
        int(normalized.duplicated(subset=["order_id", "item_id"]).sum()),
    )
    print("status_raw =")
    print(raw["status"].value_counts(dropna=False).to_string())
    print("sample =")
    print(raw.head(5).to_string(index=False))


def clean() -> None:
    """清洗并写 clean_orders.csv；打印计数报告。"""
    clean_df, report = clean_orders(load_orders())
    print("report =", report)
    print("dtypes_after =", {column: str(dtype) for column, dtype in clean_df.dtypes.items()})
    print(clean_df.head(5).to_string(index=False))
    EXPORTS_DIR.mkdir(parents=True, exist_ok=True)
    path = EXPORTS_DIR / "clean_orders.csv"
    clean_df.to_csv(path, index=False, encoding="utf-8-sig")
    LOGGER.info("wrote %s", path)


def group() -> None:
    """按状态聚合，打印 size/count/sum/mean/nunique 的对照。"""
    clean_df, _ = clean_orders(load_orders())
    summary = summarize_by_status(clean_df)
    print(summary.to_string(index=False))


def merge() -> None:
    """inner/left 对照，打印行数、_merge 计数和未匹配商品。"""
    clean_df, _ = clean_orders(load_orders())
    products = load_products()
    inner, left = compare_inner_left(clean_df, products)
    print("clean_rows =", len(clean_df))
    print("inner_rows =", len(inner))
    print("left_rows =", len(left))
    print("merge_counts =", left["_merge"].value_counts().to_dict())
    unmatched = sorted(left.loc[left["_merge"] == "left_only", "item_id"].unique())
    print("unmatched_item_ids =", unmatched)


def pipeline() -> None:
    """跑完整管线，写清洗表和品类汇总。"""
    _, _, summary, report = run_pipeline()
    print("report =", report)
    print("summary =")
    print(summary.to_string(index=False))
    print("wrote", EXPORTS_DIR / "clean_orders.csv")
    print("wrote", EXPORTS_DIR / "summary_by_category.csv")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="第 20 章 Pandas 订单清洗示例")
    parser.add_argument(
        "command",
        choices=["inspect", "clean", "group", "merge", "pipeline"],
        help="要执行的子命令",
    )
    return parser


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    args = build_parser().parse_args()
    actions = {
        "inspect": inspect,
        "clean": clean,
        "group": group,
        "merge": merge,
        "pipeline": pipeline,
    }
    actions[args.command]()


if __name__ == "__main__":
    main()
