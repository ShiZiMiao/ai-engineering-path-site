from __future__ import annotations

import sqlite3


def test_inner_and_left_row_counts(db: sqlite3.Connection) -> None:
    row = db.execute(
        "SELECT "
        "(SELECT COUNT(*) FROM order_items AS i "
        " JOIN products AS p ON p.item_id = i.item_id) AS inner_rows, "
        "(SELECT COUNT(*) FROM order_items AS i "
        " LEFT JOIN products AS p ON p.item_id = i.item_id) AS left_rows"
    ).fetchone()
    assert (row["inner_rows"], row["left_rows"]) == (54, 56)


def test_unmatched_item_ids(db: sqlite3.Connection) -> None:
    rows = db.execute(
        "SELECT i.order_id, i.item_id "
        "FROM order_items AS i "
        "LEFT JOIN products AS p ON p.item_id = i.item_id "
        "WHERE p.item_id IS NULL "
        "ORDER BY i.order_id, i.item_id"
    ).fetchall()
    assert [(row["order_id"], row["item_id"]) for row in rows] == [
        ("O0031", "SP099"),
        ("O0032", "SP099"),
    ]


def test_three_table_category_summary(db: sqlite3.Connection) -> None:
    rows = db.execute(
        "SELECT COALESCE(p.category, '未匹配') AS category, "
        "COUNT(*) AS lines, COUNT(DISTINCT o.order_id) AS orders, "
        "SUM(CASE WHEN o.status = '已完成' "
        "THEN i.quantity * i.unit_price END) AS gmv "
        "FROM orders AS o "
        "JOIN order_items AS i ON i.order_id = o.order_id "
        "LEFT JOIN products AS p ON p.item_id = i.item_id "
        "GROUP BY COALESCE(p.category, '未匹配')"
    ).fetchall()
    data = {row["category"]: (row["lines"], row["orders"], row["gmv"]) for row in rows}
    assert data == {
        "数码": (20, 19, 5760.0),
        "家具": (13, 13, 1440.0),
        "生活用品": (14, 14, 610.0),
        "未匹配": (2, 2, 150.0),
        "图书": (7, 7, 100.0),
    }


def test_order_line_counts_are_not_additive_across_categories(
    db: sqlite3.Connection,
) -> None:
    category_orders = db.execute(
        "SELECT COUNT(DISTINCT order_id) FROM v_order_lines WHERE category = '数码'"
    ).fetchone()[0]
    total_orders = db.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
    assert category_orders == 19
    assert total_orders == 44
