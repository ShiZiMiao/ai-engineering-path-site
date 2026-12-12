from __future__ import annotations

import pytest

from load import load_dataset
from stats import pair_count, pearson_r


@pytest.fixture(scope="module")
def lines():
    data, _ = load_dataset()
    return data


def test_pair_count(lines) -> None:
    assert pair_count(lines) == 39


def test_pearson_r(lines) -> None:
    assert pearson_r(lines) == pytest.approx(0.486, abs=0.005)


def test_group_counts(lines) -> None:
    completed = lines.loc[lines["status"].eq("已完成") & lines["amount"].notna()]
    counts = completed["category"].value_counts().to_dict()
    assert counts == {"数码": 14, "家具": 9, "生活用品": 9, "图书": 5, "未匹配": 2}
