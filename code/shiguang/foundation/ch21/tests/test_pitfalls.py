from __future__ import annotations

import sqlite3


def test_null_comparison_returns_nothing(db: sqlite3.Connection) -> None:
    equal_null = db.execute("SELECT COUNT(*) FROM order_items WHERE unit_price = NULL")
    is_null = db.execute("SELECT COUNT(*) FROM order_items WHERE unit_price IS NULL")
    assert equal_null.fetchone()[0] == 0
    assert is_null.fetchone()[0] == 3


def test_join_fanout_doubles_sum(db: sqlite3.Connection) -> None:
    db.executescript(
        """
        CREATE TEMP TABLE a (id INTEGER);
        CREATE TEMP TABLE b (id INTEGER, v INTEGER);
        CREATE TEMP TABLE c (id INTEGER, w INTEGER);
        INSERT INTO a VALUES (1), (2);
        INSERT INTO b VALUES (1, 10), (1, 20), (2, 30);
        INSERT INTO c VALUES (1, 1), (1, 1), (2, 1);
        """
    )
    naive = db.execute(
        "SELECT SUM(b.v) FROM a JOIN b ON b.id = a.id JOIN c ON c.id = a.id"
    ).fetchone()[0]
    fixed = db.execute(
        "SELECT SUM(total) FROM ("
        "  SELECT a.id, SUM(b.v) AS total"
        "  FROM a JOIN b ON b.id = a.id"
        "  GROUP BY a.id"
        ")"
    ).fetchone()[0]
    assert naive == 90
    assert fixed == 60


def test_integer_division_truncates(db: sqlite3.Connection) -> None:
    row = db.execute("SELECT 39 / 44 AS bad, 39.0 / 44 AS good").fetchone()
    assert row["bad"] == 0
    assert abs(row["good"] - 39 / 44) < 1e-12


def test_trim_handles_trailing_spaces(db: sqlite3.Connection) -> None:
    db.executescript(
        """
        CREATE TEMP TABLE statuses (status TEXT);
        INSERT INTO statuses VALUES ('已完成 '), ('已完成');
        """
    )
    raw = db.execute("SELECT COUNT(*) FROM statuses WHERE status = '已完成'").fetchone()[0]
    trimmed_cursor = db.execute("SELECT COUNT(*) FROM statuses WHERE TRIM(status) = '已完成'")
    trimmed = trimmed_cursor.fetchone()[0]
    assert trimmed == 2
    assert raw <= trimmed
