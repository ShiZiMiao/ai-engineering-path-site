from __future__ import annotations

import pytest

from load import load_dataset
from stats import amount_lines, category_summary, summary_stats


@pytest.fixture(scope="module")
def lines():
    data, _ = load_dataset()
    return data


def test_summary_stats(lines) -> None:
    stats = summary_stats(amount_lines(lines)["amount"])
    assert stats["n"] == 39
    assert stats["mean"] == pytest.approx(206.67, abs=0.01)
    assert stats["median"] == pytest.approx(150.0)
    assert stats["q1"] == pytest.approx(62.5)
    assert stats["q3"] == pytest.approx(240.0)
    assert stats["iqr"] == pytest.approx(177.5)
    assert stats["upper_fence"] == pytest.approx(506.25)


def test_outliers(lines) -> None:
    stats = summary_stats(amount_lines(lines)["amount"])
    values = amount_lines(lines)["amount"]
    assert int((values > stats["upper_fence"]).sum()) == 4
    assert sorted(values[values > stats["upper_fence"]].tolist()) == [840.0] * 4


def test_category_summary(lines) -> None:
    summary = category_summary(lines)
    assert summary["gmv"].to_dict() == {
        "数码": 5760.0,
        "家具": 1440.0,
        "生活用品": 610.0,
        "未匹配": 150.0,
        "图书": 100.0,
    }
    assert summary.loc["数码", "lines"] == 20
    assert summary.loc["数码", "orders"] == 19
    assert summary["share"].sum() == pytest.approx(1.0)
