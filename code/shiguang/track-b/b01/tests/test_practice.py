"""practice.py 默认逐条 skip；填完一个 TODO 再删对应 skip。"""

from __future__ import annotations

import pytest

import practice


def test_window_zero_reason() -> None:
    pytest.skip("TODO 1")
    assert practice.window_zero_reason({"days_since_last_active": "120", "orders_90d": "0"})


def test_agreement_and_kappa() -> None:
    pytest.skip("TODO 2")
    result = practice.agreement_and_kappa(["通过", "通过", "拒绝"], ["通过", "拒绝", "拒绝"])
    assert result["raw_agreement"] == pytest.approx(2 / 3)
    assert result["kappa"] is not None
    assert result["kappa"] == pytest.approx(0.4)


def test_arbitrate() -> None:
    pytest.skip("TODO 3")
    assert practice.arbitrate("通过", "通过") == "通过"


def test_role_mapping_has_no_split() -> None:
    pytest.skip("TODO 4")
    assert practice.role_mapping_has_no_split({"time_col": None, "group_col": None, "split_col": None})
