from __future__ import annotations

import sqlite3

import pytest


def test_foreign_key_is_enforced(db: sqlite3.Connection) -> None:
    with pytest.raises(sqlite3.IntegrityError):
        with db:
            db.execute(
                "INSERT INTO order_items (order_id, item_id, quantity, unit_price) "
                "VALUES ('O9999', 'SP001', 1, 280)"
            )


def test_check_constraint_rejects_unknown_status(db: sqlite3.Connection) -> None:
    with pytest.raises(sqlite3.IntegrityError):
        with db:
            db.execute("INSERT INTO orders (order_id, status) VALUES ('O9998', '已发货')")


def test_primary_key_rejects_null(db: sqlite3.Connection) -> None:
    with pytest.raises(sqlite3.IntegrityError):
        with db:
            db.execute("INSERT INTO orders (order_id, status) VALUES (NULL, '已完成')")
    with pytest.raises(sqlite3.IntegrityError):
        with db:
            db.execute(
                "INSERT INTO products (item_id, title, category) VALUES (?, ?, ?)",
                (None, "x", "数码"),
            )


def test_transaction_rolls_back_order_and_items(db: sqlite3.Connection) -> None:
    with pytest.raises(sqlite3.IntegrityError):
        with db:
            db.execute("INSERT INTO orders (order_id, status) VALUES ('O9997', '已完成')")
            db.execute(
                "INSERT INTO order_items (order_id, item_id, quantity, unit_price) "
                "VALUES ('O9997', 'SP001', 1, 280)"
            )
            db.execute(
                "INSERT INTO order_items (order_id, item_id, quantity, unit_price) "
                "VALUES ('O9997', 'SP001', 2, 280)"
            )
    orders = db.execute("SELECT COUNT(*) FROM orders WHERE order_id = 'O9997'").fetchone()[0]
    items = db.execute("SELECT COUNT(*) FROM order_items WHERE order_id = 'O9997'").fetchone()[0]
    assert (orders, items) == (0, 0)
