"""practice.py 默认逐条 skip；填完一个 TODO 再删对应 skip。"""

from __future__ import annotations

import pytest

import practice


def test_ledger_consistent() -> None:
    pytest.skip("TODO 1")
    ledger = {
        "raw": 14,
        "clean": 11,
        "dedup_exact": 9,
        "dedup_near": 7,
        "final": 7,
        "dropped": {
            "clean": {"license": 1, "short_text": 1, "pii_marker": 1},
            "exact_dedup": 2,
            "near_dedup": 2,
        },
        "split": {"train": 4, "val": 1, "test": 2},
    }
    assert practice.ledger_consistent(ledger)


def test_agreement_and_kappa() -> None:
    pytest.skip("TODO 2")
    result = practice.agreement_and_kappa(["通过", "通过", "拒绝"], ["通过", "拒绝", "拒绝"])
    assert result["raw_agreement"] == pytest.approx(2 / 3)
    assert result["kappa"] is not None
    assert result["kappa"] == pytest.approx(0.4)


def test_arbitrate() -> None:
    pytest.skip("TODO 3")
    assert practice.arbitrate("通过", "通过") == "通过"


def test_null_role_names() -> None:
    pytest.skip("TODO 4")
    contract = {
        "time_col": None,
        "text_col": None,
        "label_col": None,
        "split_col": None,
        "group_col": "tenant",
    }
    assert practice.null_role_names(contract) == ["time_col", "text_col", "label_col", "split_col"]
