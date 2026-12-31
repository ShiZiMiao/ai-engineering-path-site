from __future__ import annotations

import pytest

from load import load_dataset
from practice import correlation, gmv_share, iqr_flags, mean_and_median
from stats import amount_lines


@pytest.fixture(scope="module")
def lines():
    data, _ = load_dataset()
    return data


@pytest.mark.skip(reason="TODO: 填完 mean_and_median 后去掉 skip")
def test_mean_and_median(lines) -> None:
    mean, median = mean_and_median(amount_lines(lines)["amount"])
    assert mean == pytest.approx(206.67, abs=0.01)
    assert median == pytest.approx(150.0)


@pytest.mark.skip(reason="TODO: 填完 iqr_flags 后去掉 skip")
def test_iqr_flags(lines) -> None:
    flags = iqr_flags(amount_lines(lines)["amount"])
    assert int(flags.sum()) == 4


@pytest.mark.skip(reason="TODO: 填完 correlation 后去掉 skip")
def test_correlation(lines) -> None:
    assert correlation(amount_lines(lines)) == pytest.approx(0.486, abs=0.005)


@pytest.mark.skip(reason="TODO: 填完 gmv_share 后去掉 skip")
def test_gmv_share(lines) -> None:
    assert gmv_share(lines, "数码") == pytest.approx(5760.0 / 8060.0)
