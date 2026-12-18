from __future__ import annotations

import pytest

from clean import clean_orders
from group import summarize_by_status
from load import load_orders


def test_status_summary_counts() -> None:
    clean, _ = clean_orders(load_orders())
    summary = summarize_by_status(clean).set_index("status")

    assert summary.loc["已完成", "lines"] == 44
    assert summary.loc["已完成", "amount_count"] == 39
    assert summary.loc["已完成", "orders"] == 32
    assert summary.loc["已完成", "amount_sum"] == pytest.approx(8060.0)
    assert summary.loc["已完成", "amount_mean"] == pytest.approx(8060.0 / 39)

    assert summary.loc["已取消", "lines"] == 6
    assert summary.loc["已取消", "amount_sum"] == pytest.approx(970.0)

    assert summary.loc["退款中", "lines"] == 4
    assert summary.loc["退款中", "amount_sum"] == pytest.approx(1075.0)

    assert summary.loc["未知", "lines"] == 2
    assert summary.loc["未知", "amount_sum"] == pytest.approx(150.0)


def test_size_counts_rows_and_count_skips_nan() -> None:
    clean, _ = clean_orders(load_orders())
    summary = summarize_by_status(clean).set_index("status")
    assert summary.loc["已完成", "lines"] == 44
    assert summary.loc["已完成", "amount_count"] == 39
    assert summary.loc["已完成", "lines"] - summary.loc["已完成", "amount_count"] == 5


def test_unknown_status_is_included() -> None:
    clean, _ = clean_orders(load_orders())
    summary = summarize_by_status(clean)
    assert "未知" in set(summary["status"])
