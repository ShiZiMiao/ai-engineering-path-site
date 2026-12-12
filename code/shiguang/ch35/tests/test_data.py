"""数据生成与切分：行数、字段、基率、时间窗口、无重叠。"""

from __future__ import annotations

from checks import validate_raw
from data import END_DATE, N_ROWS, N_UNIQUE, START_DATE, TABLE_COLUMNS, generate_raw
from split import parse_dates, split_by_time


def test_generate_raw_shape_and_rates() -> None:
    df = generate_raw()
    assert len(df) == N_ROWS
    assert list(df.columns) == list(TABLE_COLUMNS)
    assert df["listing_id"].nunique() == N_UNIQUE
    assert 0.30 <= df["sold_price"].notna().mean() <= 0.40
    assert 0.04 <= df["risk_label"].mean() <= 0.06


def test_dates_and_status() -> None:
    df = generate_raw()
    listed = parse_dates(df["listed_at"])
    assert listed.min() >= START_DATE
    assert listed.max() <= END_DATE
    sold = df["sold_price"].notna()
    assert df.loc[sold, "sold_at"].notna().all()
    assert df.loc[~sold, "sold_at"].isna().all()
    assert (parse_dates(df.loc[sold, "sold_at"]) >= listed[sold]).all()


def test_split_by_time_no_overlap() -> None:
    df = generate_raw()
    splits = split_by_time(df)
    assert len(splits.train) > len(splits.val) > 0
    assert len(splits.test) > 0
    assert not set(splits.train["listing_id"]) & set(splits.val["listing_id"])
    assert not set(splits.train["listing_id"]) & set(splits.test["listing_id"])
    assert not set(splits.val["listing_id"]) & set(splits.test["listing_id"])
    assert parse_dates(splits.train["listed_at"]).max() < parse_dates(splits.val["listed_at"]).min()
    assert parse_dates(splits.val["listed_at"]).max() < parse_dates(splits.test["listed_at"]).min()


def test_validate_raw() -> None:
    df = generate_raw()
    info = validate_raw(df)
    assert info["rows"] == N_ROWS
    assert info["unique_ids"] == N_UNIQUE
    assert info["duplicate_rows"] == N_ROWS - N_UNIQUE
    assert int(df.duplicated().sum()) == 40
    duplicated = df[df.duplicated(subset="listing_id", keep=False)]
    conflict_groups = sum(
        1 for _, group in duplicated.groupby("listing_id") if len(group.drop_duplicates()) > 1
    )
    assert conflict_groups == 10
    assert int(df["listed_price"].map(lambda value: "," in str(value)).sum()) >= 1
