from __future__ import annotations

import pandas as pd
from data import make_listings
from quality import quality_report

COLUMNS = [
    "listing_id",
    "listed_price",
    "sold_price",
    "condition",
    "usage_months",
    "switch_type",
    "has_box",
    "title",
    "listed_at",
]


def test_columns() -> None:
    assert list(make_listings().columns) == COLUMNS


def test_rows() -> None:
    assert len(make_listings()) == 240


def test_seed_reproducible() -> None:
    pd.testing.assert_frame_equal(make_listings(seed=42), make_listings(seed=42))


def test_missing_counts() -> None:
    report = quality_report(make_listings())
    assert report["missing_condition"] == 14
    assert report["missing_usage_months"] == 16
    assert report["missing_switch_type"] == 8
    assert report["missing_has_box"] == 10
    assert report["missing_listed_at"] == 3
    assert report["rows_with_any_missing"] == 51


def test_duplicate_counts() -> None:
    report = quality_report(make_listings())
    assert report["unique_listing_id"] == 234
    assert report["exact_duplicate_rows"] == 4
    assert report["conflict_ids"] == 2
    assert report["conflicting_rows"] == 4
    assert report["duplicate_id_rows"] == 12


def test_alias_counts() -> None:
    report = quality_report(make_listings())
    assert report["condition_alias"] == 6
    assert report["has_box_alias"] == 7
    assert report["switch_type_space"] == 5
    assert report["date_non_iso"] == 60


def test_outliers() -> None:
    report = quality_report(make_listings())
    assert report["price_outlier"] == 2
    assert report["usage_outlier"] == 2
    assert report["price_outlier_9999"] == 1
    assert report["price_outlier_9"] == 1
    assert report["usage_outlier_negative"] == 1
    assert report["usage_outlier_240"] == 1


def test_unmapped_values_are_counted() -> None:
    report = quality_report(make_listings())
    assert report["condition_unmapped"] == 0
    assert report["has_box_unmapped"] == 0
    assert report["switch_type_unmapped"] == 0


def test_label_and_title_complete() -> None:
    report = quality_report(make_listings())
    assert report["title_empty"] == 0
    assert report["sold_price_missing"] == 0
    assert report["listed_at_unparseable"] == 0
