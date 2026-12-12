from __future__ import annotations

import pandas as pd
import pytest

from pipeline import run_pipeline


def test_pipeline_writes_outputs(tmp_path) -> None:
    clean, merged, summary, report = run_pipeline(out_dir=tmp_path)

    assert len(clean) == 56
    assert len(merged) == 56
    assert len(summary) == 5
    assert report == {
        "raw_rows": 60,
        "duplicate_rows": 4,
        "clean_rows": 56,
        "missing_price_or_quantity": 5,
        "unknown_status": 2,
        "unmatched_item_rows": 2,
    }

    clean_path = tmp_path / "clean_orders.csv"
    summary_path = tmp_path / "summary_by_category.csv"
    assert clean_path.exists()
    assert summary_path.exists()

    written_clean = pd.read_csv(clean_path)
    written_summary = pd.read_csv(summary_path)
    assert len(written_clean) == 56
    assert len(written_summary) == 5
    assert written_summary["gmv"].sum() == pytest.approx(8060.0)
    assert written_summary["line_share"].sum() == pytest.approx(1.0)


def test_pipeline_is_deterministic(tmp_path) -> None:
    clean_a, _, summary_a, report_a = run_pipeline(out_dir=tmp_path / "a")
    clean_b, _, summary_b, report_b = run_pipeline(out_dir=tmp_path / "b")

    assert report_a == report_b
    pd.testing.assert_frame_equal(clean_a, clean_b)
    pd.testing.assert_frame_equal(summary_a, summary_b)
