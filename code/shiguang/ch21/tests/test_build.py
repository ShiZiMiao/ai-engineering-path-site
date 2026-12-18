from __future__ import annotations

import sqlite3


def test_table_counts(db: sqlite3.Connection) -> None:
    counts = {
        table: db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        for table in ("products", "orders", "order_items", "v_order_lines")
    }
    assert counts == {
        "products": 8,
        "orders": 44,
        "order_items": 56,
        "v_order_lines": 56,
    }


def test_detail_status_counts(db: sqlite3.Connection) -> None:
    rows = db.execute(
        "SELECT status, COUNT(*) AS lines FROM v_order_lines GROUP BY status"
    ).fetchall()
    assert {row["status"]: row["lines"] for row in rows} == {
        "已完成": 44,
        "已取消": 6,
        "退款中": 4,
        "未知": 2,
    }


def test_order_status_counts(db: sqlite3.Connection) -> None:
    rows = db.execute("SELECT status, COUNT(*) AS orders FROM orders GROUP BY status").fetchall()
    assert {row["status"]: row["orders"] for row in rows} == {
        "已完成": 32,
        "已取消": 6,
        "退款中": 4,
        "未知": 2,
    }


def test_unmatched_rows(db: sqlite3.Connection) -> None:
    count = db.execute(
        "SELECT COUNT(*) FROM order_items AS i "
        "LEFT JOIN products AS p ON p.item_id = i.item_id "
        "WHERE p.item_id IS NULL"
    ).fetchone()[0]
    assert count == 2


def test_completed_gmv(db: sqlite3.Connection) -> None:
    gmv = db.execute("SELECT SUM(amount) FROM v_order_lines WHERE status = '已完成'").fetchone()[0]
    assert gmv == 8060.0


def test_integrity(db: sqlite3.Connection) -> None:
    assert db.execute("PRAGMA foreign_key_check").fetchall() == []
    assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
