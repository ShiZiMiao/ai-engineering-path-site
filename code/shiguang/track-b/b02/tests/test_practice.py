"""practice.py 默认逐条 skip；填完一个 TODO 再删对应 skip。"""

from __future__ import annotations

import pytest

import practice


def test_pick_metrics() -> None:
    pytest.skip("TODO 1")
    result = practice.pick_metrics("ranking")
    assert "main" in result and "guardrail" in result and "reason" in result


def test_report_missing_fields() -> None:
    pytest.skip("TODO 2")
    assert "eval_set_version" in practice.report_missing_fields({"metrics": []})


def test_split_has_leakage() -> None:
    pytest.skip("TODO 3")
    rows = [
        {"id": "r1", "group": "g1", "split": "train"},
        {"id": "r2", "group": "g1", "split": "val"},
    ]
    assert practice.split_has_leakage(rows) is True
    clean = [
        {"id": "r1", "group": "g1", "split": "train"},
        {"id": "r2", "group": "g2", "split": "val"},
    ]
    assert practice.split_has_leakage(clean) is False


def test_regression_gate() -> None:
    pytest.skip("TODO 4")
    assert practice.regression_gate(0.70, 0.69, 0.02) == "pass"
    assert practice.regression_gate(0.70, 0.60, 0.02) == "fail"
