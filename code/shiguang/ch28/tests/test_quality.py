from __future__ import annotations

import pandas as pd
import pytest
from data import make_listings
from quality import (
    clean_for_modeling,
    parse_listed_at,
    split_report,
    time_split,
)


def test_clean_rows() -> None:
    cleaned, report = clean_for_modeling(make_listings())
    assert report["clean_rows"] == 229
    assert len(cleaned) == 229
    assert report["excluded_conflict_rows"] == 4
    assert report["excluded_missing_date_rows"] == 3


def test_needs_review_all_false_after_clean() -> None:
    cleaned, _ = clean_for_modeling(make_listings())
    assert "needs_review" in cleaned.columns
    assert not cleaned["needs_review"].any()


def test_dates_parsed() -> None:
    cleaned, _ = clean_for_modeling(make_listings())
    assert cleaned["listed_at_parsed"].notna().all()


def test_aliases_normalized() -> None:
    cleaned, _ = clean_for_modeling(make_listings())
    assert set(cleaned["condition"].dropna()) <= {"八成新", "九成新", "全新"}
    assert set(cleaned["has_box"].dropna()) <= {"是", "否"}
    assert not cleaned["switch_type"].dropna().str.endswith(" ").any()
    assert not cleaned["condition_unmapped"].any()
    assert not cleaned["has_box_unmapped"].any()


def test_listing_id_normalized_before_dedup() -> None:
    cleaned, _ = clean_for_modeling(make_listings())
    base = cleaned.iloc[[0]].copy()
    first = base.copy()
    first["listing_id"] = " f9999 "
    second = base.copy()
    second["listing_id"] = "f9999"
    raw = pd.concat([first, second], ignore_index=True)
    cleaned_again, report = clean_for_modeling(raw)
    assert report["excluded_exact_duplicate_rows"] == 1
    assert len(cleaned_again) == 1
    assert cleaned_again.loc[0, "listing_id"] == "F9999"


def test_missing_label_excluded() -> None:
    cleaned, _ = clean_for_modeling(make_listings())
    raw = cleaned.copy()
    raw["sold_price"] = raw["sold_price"].astype(float)
    raw.loc[raw.index[0], "sold_price"] = float("nan")
    cleaned_again, report = clean_for_modeling(raw)
    assert report["excluded_label_missing_rows"] == 1
    assert len(cleaned_again) == len(cleaned) - 1


def test_parse_multiple_formats() -> None:
    values = pd.Series(["2024-01-01", "2024/1/1", "2024年1月1日", None])
    parsed = parse_listed_at(values)
    assert int(parsed.notna().sum()) == 3


def test_time_split_disjoint_and_ordered() -> None:
    cleaned, _ = clean_for_modeling(make_listings())
    train, val, test = time_split(cleaned)
    assert len(train) + len(val) + len(test) == len(cleaned)
    assert set(train.index).isdisjoint(val.index)
    assert set(train.index).isdisjoint(test.index)
    assert set(val.index).isdisjoint(test.index)

    report = split_report(train, val, test)
    assert report["time_order_ok"] is True


def test_same_day_not_cross_split() -> None:
    cleaned, _ = clean_for_modeling(make_listings())
    train, val, test = time_split(cleaned)
    train_dates = set(train["listed_at_parsed"])
    val_dates = set(val["listed_at_parsed"])
    test_dates = set(test["listed_at_parsed"])
    assert train_dates.isdisjoint(val_dates)
    assert train_dates.isdisjoint(test_dates)
    assert val_dates.isdisjoint(test_dates)


def test_time_split_empty_raises() -> None:
    cleaned, _ = clean_for_modeling(make_listings())
    with pytest.raises(ValueError):
        time_split(cleaned.head(1))
