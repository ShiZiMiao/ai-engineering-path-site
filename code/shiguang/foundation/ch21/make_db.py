"""Build the chapter 21 SQLite teaching database from the chapter 20 CSV sample."""

from __future__ import annotations

import argparse
import csv
import logging
import sqlite3
from pathlib import Path
from typing import Any

DATA_DIR = Path(__file__).resolve().parent
SCHEMA_PATH = DATA_DIR / "schema.sql"
DEFAULT_DB = DATA_DIR / "shiguang.db"
STATUSES = ("已完成", "已取消", "退款中", "未知")
PRODUCT_COLUMNS = ("item_id", "title", "price", "condition", "category")
ORDER_COLUMNS = ("order_id", "item_id", "quantity", "unit_price", "status")
log = logging.getLogger(__name__)


def read_products(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    if len(rows) != 8:
        raise ValueError(f"products.csv 应为 8 行，实际 {len(rows)} 行")
    for row in rows:
        missing = [column for column in PRODUCT_COLUMNS if column not in row]
        if missing:
            raise ValueError(f"products.csv 缺少列：{missing}")
    return rows


def _parse_quantity(value: str) -> int | None:
    text = value.strip().removesuffix("件").strip()
    return int(text) if text else None


def _parse_price(value: str) -> float | None:
    text = value.strip().removeprefix("¥").replace(",", "").strip()
    return float(text) if text else None


def clean_orders(path: Path) -> tuple[list[dict[str, Any]], dict[str, int]]:
    with path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    for row in rows:
        missing = [column for column in ORDER_COLUMNS if column not in row]
        if missing:
            raise ValueError(f"orders.csv 缺少列：{missing}")

    seen: set[tuple[str, str]] = set()
    cleaned: list[dict[str, Any]] = []
    duplicate_rows = 0
    missing_price_or_quantity = 0
    unknown_status = 0
    for row in rows:
        order_id = row["order_id"].strip()
        item_id = row["item_id"].strip().upper()
        quantity = _parse_quantity(row["quantity"])
        unit_price = _parse_price(row["unit_price"])
        status = row["status"].strip() or "未知"
        if status not in STATUSES:
            raise ValueError(f"未知状态：{status!r}")
        key = (order_id, item_id)
        if key in seen:
            duplicate_rows += 1
            continue
        seen.add(key)
        if quantity is None or unit_price is None:
            missing_price_or_quantity += 1
        if status == "未知":
            unknown_status += 1
        cleaned.append(
            {
                "order_id": order_id,
                "item_id": item_id,
                "quantity": quantity,
                "unit_price": unit_price,
                "status": status,
            }
        )
    report = {
        "raw_rows": len(rows),
        "clean_rows": len(cleaned),
        "duplicate_rows": duplicate_rows,
        "missing_price_or_quantity": missing_price_or_quantity,
        "unknown_status": unknown_status,
    }
    return cleaned, report


def _orders_from_lines(lines: list[dict[str, Any]]) -> list[tuple[str, str]]:
    status_by_order: dict[str, str] = {}
    for line in lines:
        order_id = line["order_id"]
        status = line["status"]
        previous = status_by_order.setdefault(order_id, status)
        if previous != status:
            raise ValueError(f"订单 {order_id} 的状态不一致：{previous!r} vs {status!r}")
    return sorted(status_by_order.items())


def build_database(db_path: Path = DEFAULT_DB, force: bool = False) -> dict[str, int]:
    if db_path.exists():
        if not force:
            raise FileExistsError(f"{db_path} 已存在；加 --force 或先删除")
        for suffix in ("", "-wal", "-shm"):
            Path(f"{db_path}{suffix}").unlink(missing_ok=True)

    log.info("building %s", db_path)
    products = read_products(DATA_DIR / "products.csv")
    lines, report = clean_orders(DATA_DIR / "orders.csv")
    orders = _orders_from_lines(lines)

    connection = sqlite3.connect(db_path)
    try:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        with connection:
            connection.executemany(
                "INSERT INTO products (item_id, title, price, condition, category) "
                "VALUES (?, ?, ?, ?, ?)",
                [
                    (
                        row["item_id"].strip().upper(),
                        row["title"].strip(),
                        row["price"].strip(),
                        row["condition"].strip(),
                        row["category"].strip(),
                    )
                    for row in products
                ],
            )
            connection.executemany(
                "INSERT INTO orders (order_id, status) VALUES (?, ?)",
                orders,
            )
            connection.executemany(
                "INSERT INTO order_items (order_id, item_id, quantity, unit_price) "
                "VALUES (?, ?, ?, ?)",
                [
                    (
                        line["order_id"],
                        line["item_id"],
                        line["quantity"],
                        line["unit_price"],
                    )
                    for line in lines
                ],
            )
        fk_errors = connection.execute("PRAGMA foreign_key_check").fetchall()
        if fk_errors:
            raise ValueError(f"外键检查失败：{fk_errors}")
        integrity = connection.execute("PRAGMA integrity_check").fetchone()
        if not integrity or integrity[0] != "ok":
            raise ValueError(f"完整性检查失败：{integrity}")
        report["orders"] = connection.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
        report["order_items"] = connection.execute("SELECT COUNT(*) FROM order_items").fetchone()[0]
        report["products"] = connection.execute("SELECT COUNT(*) FROM products").fetchone()[0]
        report["unmatched_item_rows"] = connection.execute(
            "SELECT COUNT(*) FROM order_items AS i "
            "LEFT JOIN products AS p ON p.item_id = i.item_id "
            "WHERE p.item_id IS NULL"
        ).fetchone()[0]
    finally:
        connection.close()
    log.info(
        "loaded %d orders, %d order_items, %d products",
        report["orders"],
        report["order_items"],
        report["products"],
    )
    return report


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    parser = argparse.ArgumentParser(description="Build the chapter 21 SQLite database.")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB, help="database path")
    parser.add_argument("--force", action="store_true", help="rebuild an existing database")
    args = parser.parse_args()
    try:
        report = build_database(args.db, force=args.force)
    except (FileExistsError, ValueError) as exc:
        parser.error(str(exc))
    for key in (
        "raw_rows",
        "clean_rows",
        "duplicate_rows",
        "missing_price_or_quantity",
        "unknown_status",
        "orders",
        "order_items",
        "products",
        "unmatched_item_rows",
    ):
        print(f"{key} = {report[key]}")


if __name__ == "__main__":
    main()
