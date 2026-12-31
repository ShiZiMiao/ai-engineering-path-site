"""数据口径：600 行、甲乙 360/240、基率 20%/35%、固定切分。"""

from __future__ import annotations

from data import (
    BASE_RATES,
    FEATURE_COLUMNS,
    GROUP_SIZES,
    LABEL,
    SPLIT_SEED,
    TABLE_COLUMNS,
    generate_cases,
)
from split import split_cases


def test_generate_cases() -> None:
    df = generate_cases()
    assert df.shape == (600, 7)
    assert list(df.columns) == list(TABLE_COLUMNS)
    assert df["case_id"].is_unique
    assert df["seller_group"].value_counts().to_dict() == GROUP_SIZES
    for group, rate in BASE_RATES.items():
        assert abs(df.loc[df["seller_group"].eq(group), LABEL].mean() - rate) < 1e-12
    assert df[list(FEATURE_COLUMNS)].notna().all().all()
    assert df["desc_score"].between(0, 100).all()
    assert df["title_len"].between(5, 60).all()
    assert df["seller_tenure_days"].between(0, 900).all()


def test_proxy_association() -> None:
    df = generate_cases()
    med = df.groupby("seller_group")["seller_tenure_days"].median()
    assert med["甲"] - med["乙"] > 180


def test_split_sizes_and_partition() -> None:
    df = generate_cases()
    splits = split_cases(df, SPLIT_SEED)
    assert (len(splits.train), len(splits.val), len(splits.test)) == (360, 120, 120)
    assert splits.train["seller_group"].value_counts().to_dict() == {"甲": 216, "乙": 144}
    assert splits.test["seller_group"].value_counts().to_dict() == {"甲": 72, "乙": 48}

    ids = set(splits.train["case_id"])
    ids |= set(splits.val["case_id"])
    ids |= set(splits.test["case_id"])
    assert ids == set(df["case_id"])
    assert len(splits.train) + len(splits.val) + len(splits.test) == len(df)
