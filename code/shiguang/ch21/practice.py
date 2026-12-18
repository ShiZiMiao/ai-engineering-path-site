"""Chapter 21 practice: fill in the TODOs, then remove the matching skip in tests."""

from __future__ import annotations

import sqlite3


def count_completed_lines(connection: sqlite3.Connection) -> int:
    """TODO: 返回 status='已完成' 的明细行数。"""
    raise NotImplementedError


def gmv_by_category(connection: sqlite3.Connection) -> list[tuple[str, float]]:
    """TODO: 返回 (category, gmv)，按 gmv 降序；未匹配用 '未匹配'。"""
    raise NotImplementedError


def top_items_per_category(
    connection: sqlite3.Connection, limit: int = 2
) -> list[tuple[str, str, float]]:
    """TODO: 返回 (category, item_id, gmv)，每组前 limit 名。"""
    raise NotImplementedError


def find_unmatched_items(connection: sqlite3.Connection) -> list[str]:
    """TODO: 返回商品表中找不到的 item_id（去重、排序）。"""
    raise NotImplementedError


def share_by_item(connection: sqlite3.Connection) -> list[tuple[str, str, float]]:
    """TODO: 返回 (category, item_id, share_pct)，share_pct 为 0–100，保留 1 位小数。"""
    raise NotImplementedError
