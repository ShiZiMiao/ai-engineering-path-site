import json
from pathlib import Path

import pytest

import legacy_report
from report import load_products, print_rows, summarize, summary_to_json
from sources import CsvSource

DATA_PATH = Path(__file__).parents[1] / "products.csv"


def test_legacy_and_typed_summary_match() -> None:
    legacy = legacy_report.build_report(DATA_PATH, False, [])
    typed = summarize(load_products(CsvSource(DATA_PATH)))
    assert legacy == json.loads(summary_to_json(typed))


def test_legacy_and_typed_verbose_match(capsys: pytest.CaptureFixture[str]) -> None:
    legacy_report.build_report(DATA_PATH, True, [])
    legacy_out = capsys.readouterr().out
    print_rows(load_products(CsvSource(DATA_PATH)))
    typed_out = capsys.readouterr().out
    assert legacy_out == typed_out


def test_mutable_default_accumulates_rows() -> None:
    # 这条测试记录 bug 的存在；修完 bug 后应改成 first["count"] == second["count"]。
    first = legacy_report.build_report(DATA_PATH, False)
    second = legacy_report.build_report(DATA_PATH, False)
    assert second["count"] == 2 * first["count"]
