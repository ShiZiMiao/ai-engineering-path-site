"""B1 软件测试与数据测试：§6.12 只读派生视图 + 构造夹具（不是数据集）。"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
COMMON = BASE.parents[1] / "common" / "data-pipeline"
for p in (BASE, COMMON):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from checks import has_failure, run_checks  # noqa: E402
from pipeline import load_contract as load_common_contract  # noqa: E402
from pipeline import read_rows  # noqa: E402

from run_checks import build_report, load_contract  # noqa: E402
from view import EXPECTED_COLUMNS, N_ROWS, has_date_column, load_orders_readonly, load_view, to_rows  # noqa: E402


def test_view_shape_fields_and_no_date_column():
    df = load_view()
    assert len(df) == N_ROWS
    assert list(df.columns) == EXPECTED_COLUMNS
    assert df["user_id"].is_unique
    assert not has_date_column(list(df.columns))
    assert not df.isna().any().any()


def test_view_window_zero_is_definition_not_missing():
    df = load_view()
    far = df["days_since_last_active"] > 90
    assert far.any()
    quiet = df.loc[far, ["orders_90d", "views_90d", "active_days_90d"]]
    assert (quiet == 0).all().all()


def test_contract_null_roles_produce_skip():
    report = build_report(load_contract(BASE / "contract.json"))
    assert report["schema"]["status"] in {"pass", "fail", "skip"}
    assert report["leakage"]["status"] == "skip"
    assert any("split_col" in s for s in report["leakage"].get("skipped", []))


def test_view_checks_have_no_failure():
    report = build_report(load_contract(BASE / "contract.json"))
    assert report["schema"]["status"] == "pass"
    assert report["distribution"]["status"] == "pass"
    assert not has_failure({**report})


def test_view_load_writes_no_data_file():
    before = {p.name for p in BASE.iterdir() if p.is_file()}
    _ = load_view()
    after = {p.name for p in BASE.iterdir() if p.is_file()}
    assert before == after


def test_orders_readonly_is_not_joined():
    orders = load_orders_readonly()
    assert len(orders) == 60
    assert {"order_id", "item_id", "quantity", "unit_price", "status"} == set(orders[0])
    df = load_view()
    assert "order_id" not in df.columns
    assert "item_id" not in df.columns


def test_injected_cross_split_duplicate_goes_red():
    rows, _ = read_rows(COMMON / "fixtures" / "fixture_timestamp_leak.csv")
    contract = load_common_contract(COMMON / "fixtures" / "contract.json")
    report = run_checks(rows, contract)
    assert has_failure(report)


def test_injected_missing_column_goes_red():
    rows = to_rows(load_view())
    for row in rows:
        row.pop("orders_90d")
    report = run_checks(rows, load_contract(BASE / "contract.json"))
    assert report["schema"]["status"] == "fail"


def test_constructed_double_label_is_16_rows_and_not_a_dataset():
    path = BASE / "fixtures" / "constructed_double_label.csv"
    lines = [ln for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip() and not ln.startswith("#")]
    rows = list(csv.DictReader(lines))
    assert len(rows) == 16
    assert {r["rater1"] for r in rows} <= {"通过", "拒绝"}
    text = path.read_text(encoding="utf-8")
    assert "不是数据集" in text
    assert "A1" not in text and "A2" not in text
