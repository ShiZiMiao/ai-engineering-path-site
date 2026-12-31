"""Command-line queries for the chapter 21 SQLite teaching database."""

from __future__ import annotations

import argparse
import csv
import logging
import sqlite3
from pathlib import Path
from typing import Any

from make_db import DEFAULT_DB, build_database

DATA_DIR = Path(__file__).resolve().parent
QUERY_DIR = DATA_DIR / "queries"
EXPORT_DIR = DATA_DIR / "exports"
log = logging.getLogger(__name__)


def load_statements(name: str) -> list[str]:
    path = QUERY_DIR / name
    return [part.strip() for part in path.read_text(encoding="utf-8").split(";") if part.strip()]


def query_file(name: str, index: int) -> str:
    statements = load_statements(name)
    if index >= len(statements):
        raise IndexError(f"{name} 只有 {len(statements)} 条语句，取不到第 {index + 1} 条")
    return statements[index]


def connect(db_path: Path) -> sqlite3.Connection:
    if not db_path.exists():
        raise FileNotFoundError(f"{db_path} 不存在；先运行 python make_db.py")
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    log.debug("connected to %s", db_path)
    return connection


def print_rows(rows: list[sqlite3.Row]) -> None:
    if not rows:
        print("(no rows)")
        return
    headers = list(rows[0].keys())
    print(" | ".join(headers))
    print("-+-".join("-" * len(header) for header in headers))
    for row in rows:
        values = []
        for header in headers:
            value = row[header]
            values.append("NULL" if value is None else str(value))
        print(" | ".join(values))


def run_query(
    connection: sqlite3.Connection, sql: str, params: tuple[Any, ...] = ()
) -> list[sqlite3.Row]:
    return connection.execute(sql, params).fetchall()


def run_sql_file(connection: sqlite3.Connection, path: Path) -> None:
    for index, statement in enumerate(load_statements(path.name), start=1):
        print(f"-- statement {index}")
        print_rows(run_query(connection, statement))


def _coerce_param(value: str) -> int | float | str:
    try:
        return int(value)
    except ValueError:
        try:
            return float(value)
        except ValueError:
            return value


def cmd_status(args: argparse.Namespace) -> None:
    connection = connect(args.db)
    try:
        print_rows(run_query(connection, query_file("02_group.sql", 0)))
    finally:
        connection.close()


def cmd_category(args: argparse.Namespace) -> None:
    connection = connect(args.db)
    try:
        print_rows(run_query(connection, query_file("02_group.sql", 2)))
    finally:
        connection.close()


def cmd_top(args: argparse.Namespace) -> None:
    connection = connect(args.db)
    try:
        print_rows(run_query(connection, query_file("04_window.sql", 0)))
    finally:
        connection.close()


def cmd_share(args: argparse.Namespace) -> None:
    connection = connect(args.db)
    try:
        print_rows(run_query(connection, query_file("04_window.sql", 1)))
    finally:
        connection.close()


def cmd_running(args: argparse.Namespace) -> None:
    connection = connect(args.db)
    try:
        print_rows(run_query(connection, query_file("04_window.sql", 2)))
    finally:
        connection.close()


def cmd_join(args: argparse.Namespace) -> None:
    connection = connect(args.db)
    try:
        print("inner/left/view")
        print_rows(run_query(connection, query_file("06_join_counts.sql", 0)))
        print("unmatched")
        print_rows(run_query(connection, query_file("03_join.sql", 0)))
    finally:
        connection.close()


def cmd_basic(args: argparse.Namespace) -> None:
    connection = connect(args.db)
    try:
        run_sql_file(connection, QUERY_DIR / "01_basic.sql")
    finally:
        connection.close()


def _write_csv(path: Path, rows: list[sqlite3.Row]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(list(rows[0].keys()))
        for row in rows:
            writer.writerow([row[key] for key in row.keys()])


def cmd_export(args: argparse.Namespace) -> None:
    connection = connect(args.db)
    try:
        category_rows = run_query(connection, query_file("02_group.sql", 2))
        top_rows = run_query(connection, query_file("04_window.sql", 0))
        category_path = EXPORT_DIR / "category_summary.csv"
        top_path = EXPORT_DIR / "top_items.csv"
        _write_csv(category_path, category_rows)
        _write_csv(top_path, top_rows)
        log.info("wrote %s", category_path)
        log.info("wrote %s", top_path)
    finally:
        connection.close()


def cmd_check(args: argparse.Namespace) -> None:
    connection = connect(args.db)
    try:
        for table in ("products", "orders", "order_items"):
            count = connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            print(f"{table} = {count}")
        print(f"foreign_key_check = {connection.execute('PRAGMA foreign_key_check').fetchall()}")
        print(f"integrity_check = {connection.execute('PRAGMA integrity_check').fetchone()[0]}")
    finally:
        connection.close()


def cmd_schema(args: argparse.Namespace) -> None:
    connection = connect(args.db)
    try:
        for table in ("products", "orders", "order_items"):
            print(f"-- table_info({table})")
            print_rows(run_query(connection, f"PRAGMA table_info({table})"))
        print("-- foreign_key_list(order_items)")
        print_rows(run_query(connection, "PRAGMA foreign_key_list(order_items)"))
    finally:
        connection.close()


def cmd_query(args: argparse.Namespace) -> None:
    connection = connect(args.db)
    try:
        params = tuple(_coerce_param(value) for value in args.param)
        print_rows(run_query(connection, args.sql, params))
    finally:
        connection.close()


def cmd_explain(args: argparse.Namespace) -> None:
    connection = connect(args.db)
    try:
        print_rows(run_query(connection, f"EXPLAIN QUERY PLAN {args.sql}"))
    finally:
        connection.close()


def cmd_schema_lab(args: argparse.Namespace) -> None:
    connection = connect(args.db)
    labels = ("fk", "check")
    statements = load_statements("05_schema_lab.sql")
    try:
        for label, sql in zip(labels, statements, strict=True):
            try:
                with connection:
                    connection.execute(sql)
                print(f"{label}: unexpectedly succeeded")
            except sqlite3.IntegrityError as exc:
                print(f"{label}: IntegrityError: {exc}")
    finally:
        connection.close()


def cmd_rollback(args: argparse.Namespace) -> None:
    connection = connect(args.db)
    try:
        connection.execute("BEGIN")
        connection.execute("INSERT INTO orders (order_id, status) VALUES ('O9997', '已完成')")
        connection.execute(
            "INSERT INTO order_items (order_id, item_id, quantity, unit_price) "
            "VALUES ('O9997', 'SP001', 1, 280)"
        )
        connection.execute(
            "INSERT INTO order_items (order_id, item_id, quantity, unit_price) "
            "VALUES ('O9997', 'SP001', 2, 280)"
        )
        connection.commit()
        print("unexpectedly committed")
    except sqlite3.IntegrityError as exc:
        connection.rollback()
        print(f"IntegrityError: {exc}")
        print("rollback ok")
    finally:
        count = connection.execute(
            "SELECT COUNT(*) FROM orders WHERE order_id = 'O9997'"
        ).fetchone()[0]
        print(f"orders_with_O9997 = {count}")
        connection.close()


def cmd_build(args: argparse.Namespace) -> None:
    report = build_database(args.db, force=args.force)
    for key, value in report.items():
        print(f"{key} = {value}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Query the chapter 21 SQLite database.")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB, help="database path")
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("status").set_defaults(func=cmd_status)
    subparsers.add_parser("category").set_defaults(func=cmd_category)
    subparsers.add_parser("top").set_defaults(func=cmd_top)
    subparsers.add_parser("share").set_defaults(func=cmd_share)
    subparsers.add_parser("running").set_defaults(func=cmd_running)
    subparsers.add_parser("join").set_defaults(func=cmd_join)
    subparsers.add_parser("basic").set_defaults(func=cmd_basic)
    subparsers.add_parser("export").set_defaults(func=cmd_export)
    subparsers.add_parser("check").set_defaults(func=cmd_check)
    subparsers.add_parser("schema").set_defaults(func=cmd_schema)
    subparsers.add_parser("schema-lab").set_defaults(func=cmd_schema_lab)
    subparsers.add_parser("rollback").set_defaults(func=cmd_rollback)

    build_subparser = subparsers.add_parser("build")
    build_subparser.add_argument("--force", action="store_true")
    build_subparser.set_defaults(func=cmd_build)

    query_parser = subparsers.add_parser("query")
    query_parser.add_argument("sql")
    query_parser.add_argument("--param", action="append", default=[])
    query_parser.set_defaults(func=cmd_query)

    explain_parser = subparsers.add_parser("explain")
    explain_parser.add_argument("sql")
    explain_parser.set_defaults(func=cmd_explain)
    return parser


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    parser = build_parser()
    args = parser.parse_args()
    try:
        args.func(args)
    except (OSError, ValueError, sqlite3.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
