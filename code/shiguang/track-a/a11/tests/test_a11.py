"""A11 软件测试与数据测试：A10 用量日志只读派生视图 + 构造夹具（不是数据集）。"""

from __future__ import annotations

import csv
import hashlib
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
COMMON = BASE.parents[1] / "common" / "data-pipeline"
for p in (BASE, COMMON):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from checks import has_failure, run_checks  # noqa: E402
from pipeline import load_contract as load_common_contract  # noqa: E402
from pipeline import read_rows, run_pipeline  # noqa: E402
from run_checks import build_fixture_report, build_view_report  # noqa: E402
from view import A10_USAGE_LOG, EXPECTED_COLUMNS, SOURCE_NOTE, load_view, summary, to_rows  # noqa: E402

FIXTURE_CSV = BASE / "fixtures" / "fixture_request_log.csv"
FIXTURE_CONTRACT = BASE / "fixtures" / "fixture_request_log_contract.json"


def _sha322(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_view_shape_fields_and_unique_id():
    rows = load_view()
    assert len(rows) == 7
    assert list(rows[0].keys()) == EXPECTED_COLUMNS
    ids = [r["request_id"] for r in rows]
    assert len(ids) == len(set(ids))


def test_view_does_not_modify_a10_source():
    before = _sha322(A10_USAGE_LOG)
    _ = load_view()
    assert _sha322(A10_USAGE_LOG) == before


def test_view_load_writes_no_data_file():
    before = {p.name for p in BASE.iterdir() if p.is_file()}
    _ = load_view()
    _ = summary()
    after = {p.name for p in BASE.iterdir() if p.is_file()}
    assert before == after
    assert SOURCE_NOTE in summary()["source"]


def test_contract_null_roles_produce_skip():
    report = build_view_report()
    assert report["schema"]["status"] == "pass"
    assert report["distribution"]["status"] == "pass"
    assert report["leakage"]["status"] == "skip"
    assert any("split_col" in s for s in report["leakage"].get("skipped", []))
    assert not has_failure(report)


def test_view_missing_required_col_goes_red():
    rows = to_rows()
    for row in rows:
        row.pop("request_id")
    contract = load_common_contract(BASE / "contract.json")
    report = run_checks(rows, contract)
    assert has_failure(report)
    assert report["schema"]["status"] == "fail"


def test_fixture_pipeline_and_checks_pass():
    report = build_fixture_report()
    assert report["schema"]["status"] == "pass"
    assert report["distribution"]["status"] == "pass"
    assert report["leakage"]["status"] == "pass"
    assert not has_failure(report)
    assert report["ledger"]["raw"] == 14
    assert report["ledger"]["final"] <= report["ledger"]["dedup_near"]


def _fixture_pipeline():
    rows, _ = read_rows(FIXTURE_CSV)
    contract = load_common_contract(FIXTURE_CONTRACT)
    out, ledger, _ = run_pipeline(rows, contract)
    return out, ledger, contract


def test_fixture_ledger_identities_hold():
    _, ledger, _ = _fixture_pipeline()
    assert ledger["raw"] - ledger["clean"] == sum(ledger["dropped"]["clean"].values())
    assert ledger["clean"] - ledger["dedup_exact"] == ledger["dropped"]["exact_dedup"]
    assert ledger["dedup_exact"] - ledger["dedup_near"] == ledger["dropped"]["near_dedup"]
    assert ledger["dedup_near"] == ledger["final"] == sum(ledger["split"].values())


def test_injected_cross_split_duplicate_goes_red():
    out, _, contract = _fixture_pipeline()
    train = next(r for r in out if r["split"] == "train")
    val = next(r for r in out if r["split"] == "val")
    val["note_text"] = train["note_text"]
    report = run_checks(out, contract)
    assert report["leakage"]["status"] == "fail"
    assert any("精确重复" in r for r in report["leakage"]["reasons"])


def test_injected_group_overlap_goes_red():
    out, _, contract = _fixture_pipeline()
    train = next(r for r in out if r["split"] == "train")
    val = next(r for r in out if r["split"] == "val")
    val["group_id"] = train["group_id"]
    report = run_checks(out, contract)
    assert report["leakage"]["status"] == "fail"
    assert any("分组重叠" in r for r in report["leakage"]["reasons"])


def test_injected_time_inversion_goes_red():
    out, _, contract = _fixture_pipeline()
    val = next(r for r in out if r["split"] == "val")
    val["ts"] = "2024-01-01"
    report = run_checks(out, contract)
    assert report["leakage"]["status"] == "fail"
    assert any("时间" in r for r in report["leakage"]["reasons"])


def test_injected_forbidden_feature_goes_red():
    out, _, contract = _fixture_pipeline()
    for row in out:
        row["label_echo"] = row["label"]
    report = run_checks(out, contract)
    assert report["leakage"]["status"] == "fail"
    assert any("禁止进入特征" in r for r in report["leakage"]["reasons"])


def test_construct_fixture_is_marked_not_a_dataset():
    text = FIXTURE_CSV.read_text(encoding="utf-8")
    assert "不是数据集" in text
    assert "FX" in text
    assert "[手机号]" in text
    assert "unknown" in text


def test_constructed_double_label_is_16_rows_and_not_a_dataset():
    path = BASE / "fixtures" / "constructed_double_label.csv"
    lines = [
        ln
        for ln in path.read_text(encoding="utf-8").splitlines()
        if ln.strip() and not ln.startswith("#")
    ]
    rows = list(csv.DictReader(lines))
    assert len(rows) == 16
    assert {r["rater1"] for r in rows} <= {"通过", "拒绝"}
    text = path.read_text(encoding="utf-8")
    assert "不是数据集" in text
    assert "A1" not in text and "A2" not in text


def test_double_label_kappa_is_defined():
    from kappa import cohen_kappa

    path = BASE / "fixtures" / "constructed_double_label.csv"
    lines = [
        ln
        for ln in path.read_text(encoding="utf-8").splitlines()
        if ln.strip() and not ln.startswith("#")
    ]
    rows = list(csv.DictReader(lines))
    result = cohen_kappa([r["rater1"].strip() for r in rows], [r["rater2"].strip() for r in rows])
    assert result["raw_agreement"] == 0.875
    assert result["kappa"] is not None
    assert abs(result["kappa"] - 0.709090909) < 1e-6
