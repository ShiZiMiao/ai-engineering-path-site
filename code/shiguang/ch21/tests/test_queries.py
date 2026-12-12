from __future__ import annotations

import sqlite3

import pytest

STATUS_SQL = """
SELECT status,
       COUNT(*) AS lines,
       COUNT(amount) AS amount_lines,
       COUNT(DISTINCT order_id) AS orders,
       SUM(amount) AS amount_sum
FROM v_order_lines
GROUP BY status
"""


def test_status_aggregation(db: sqlite3.Connection) -> None:
    rows = db.execute(STATUS_SQL).fetchall()
    data = {
        row["status"]: (
            row["lines"],
            row["amount_lines"],
            row["orders"],
            row["amount_sum"],
        )
        for row in rows
    }
    assert data["已完成"] == (44, 39, 32, 8060.0)
    assert data["已取消"] == (6, 6, 6, 970.0)
    assert data["退款中"] == (4, 4, 4, 1075.0)
    assert data["未知"] == (2, 2, 2, 150.0)


def test_count_star_vs_count_column(db: sqlite3.Connection) -> None:
    row = db.execute(
        "SELECT COUNT(*) AS lines, COUNT(amount) AS amount_lines "
        "FROM v_order_lines WHERE status = '已完成'"
    ).fetchone()
    assert (row["lines"], row["amount_lines"]) == (44, 39)


def test_missing_amount_is_null(db: sqlite3.Connection) -> None:
    assert db.execute("SELECT COUNT(*) FROM v_order_lines WHERE amount IS NULL").fetchone()[0] == 5


def test_having_filters_groups(db: sqlite3.Connection) -> None:
    rows = db.execute(
        "SELECT status, COUNT(*) AS lines FROM v_order_lines GROUP BY status HAVING COUNT(*) >= 3"
    ).fetchall()
    assert {row["status"] for row in rows} == {"已完成", "已取消", "退款中"}


def test_category_summary(db: sqlite3.Connection) -> None:
    rows = db.execute(
        "SELECT COALESCE(category, '未匹配') AS category, "
        "COUNT(*) AS lines, COUNT(DISTINCT order_id) AS orders, "
        "SUM(CASE WHEN status = '已完成' THEN amount END) AS gmv "
        "FROM v_order_lines GROUP BY COALESCE(category, '未匹配')"
    ).fetchall()
    data = {row["category"]: (row["lines"], row["orders"], row["gmv"]) for row in rows}
    assert data == {
        "数码": (20, 19, 5760.0),
        "家具": (13, 13, 1440.0),
        "生活用品": (14, 14, 610.0),
        "未匹配": (2, 2, 150.0),
        "图书": (7, 7, 100.0),
    }


def test_integer_division_needs_float(db: sqlite3.Connection) -> None:
    row = db.execute("SELECT 39 / 44 AS integer_division, 39.0 / 44 AS real_division").fetchone()
    assert row["integer_division"] == 0
    assert row["real_division"] == pytest.approx(39 / 44)
