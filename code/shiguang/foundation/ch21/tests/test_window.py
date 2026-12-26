from __future__ import annotations

import sqlite3

import pytest

ITEM_GMV_SQL = """
WITH item_gmv AS (
    SELECT COALESCE(category, '未匹配') AS category,
           item_id,
           SUM(amount) AS gmv
    FROM v_order_lines
    WHERE status = '已完成' AND amount IS NOT NULL
    GROUP BY COALESCE(category, '未匹配'), item_id
)
"""

TOP_SQL = f"""{ITEM_GMV_SQL}
, ranked AS (
    SELECT category, item_id, gmv,
           ROW_NUMBER() OVER (
               PARTITION BY category
               ORDER BY gmv DESC, item_id
           ) AS rn
    FROM item_gmv
)
SELECT category, item_id, gmv, rn
FROM ranked
WHERE rn <= 2
ORDER BY CASE category
    WHEN '数码' THEN 1
    WHEN '家具' THEN 2
    WHEN '生活用品' THEN 3
    WHEN '图书' THEN 4
    ELSE 5
END, rn
"""

SHARE_SQL = f"""{ITEM_GMV_SQL}
SELECT category,
       item_id,
       gmv,
       ROUND(100.0 * gmv / SUM(gmv) OVER (PARTITION BY category), 1) AS share_pct
FROM item_gmv
ORDER BY category, gmv DESC, item_id
"""

RUNNING_SQL = """
SELECT order_id,
       item_id,
       amount,
       SUM(amount) OVER (ORDER BY order_id, item_id) AS running_total
FROM v_order_lines
WHERE status = '已完成' AND amount IS NOT NULL
ORDER BY order_id, item_id
"""


def test_top_items_per_category(db: sqlite3.Connection) -> None:
    rows = db.execute(TOP_SQL).fetchall()
    assert [(row["category"], row["item_id"], row["gmv"]) for row in rows] == [
        ("数码", "SP003", 3360.0),
        ("数码", "SP001", 1680.0),
        ("家具", "SP007", 1000.0),
        ("家具", "SP006", 440.0),
        ("生活用品", "SP002", 450.0),
        ("生活用品", "SP005", 160.0),
        ("图书", "SP004", 100.0),
        ("未匹配", "SP099", 150.0),
    ]


def test_share_sums_to_100_per_category(db: sqlite3.Connection) -> None:
    rows = db.execute(SHARE_SQL).fetchall()
    totals: dict[str, float] = {}
    for row in rows:
        totals[row["category"]] = totals.get(row["category"], 0.0) + row["share_pct"]
    assert totals
    for total in totals.values():
        assert total == pytest.approx(100.0, abs=0.1)


def test_running_total_ends_at_completed_gmv(db: sqlite3.Connection) -> None:
    rows = db.execute(RUNNING_SQL).fetchall()
    assert len(rows) == 39
    running = [row["running_total"] for row in rows]
    assert running == sorted(running)
    assert running[-1] == pytest.approx(8060.0)


def test_row_number_rank_dense_rank_with_ties(db: sqlite3.Connection) -> None:
    rows = db.execute(
        "WITH t(x) AS (VALUES (10), (20), (20), (30)) "
        "SELECT x, "
        "ROW_NUMBER() OVER (ORDER BY x) AS rn, "
        "RANK() OVER (ORDER BY x) AS rnk, "
        "DENSE_RANK() OVER (ORDER BY x) AS dense "
        "FROM t ORDER BY x"
    ).fetchall()
    assert [row["rn"] for row in rows] == [1, 2, 3, 4]
    assert [row["rnk"] for row in rows] == [1, 2, 2, 4]
    assert [row["dense"] for row in rows] == [1, 2, 2, 3]
