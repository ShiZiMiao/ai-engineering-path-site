"""practice.py 默认逐条 skip；填完一个 TODO 再删对应 skip。"""

from __future__ import annotations

import pytest

import practice


def test_pick_main_guardrail() -> None:
    pytest.skip("TODO 1")
    result = practice.pick_main_guardrail("rag")
    assert "main" in result and "guardrail" in result and "reason" in result


def test_missing_protocol_fields() -> None:
    pytest.skip("TODO 2")
    missing = practice.missing_protocol_fields({"main_metric": {"name": "f1"}})
    assert "eval_set_version" in missing
    assert "rerun_command" in missing


def test_classify_check() -> None:
    pytest.skip("TODO 3")
    assert practice.classify_check("pytest 断言") == "软件测试"
    assert practice.classify_check("A11 数据测试") == "数据测试"


def test_regression_decision() -> None:
    pytest.skip("TODO 4")
    assert practice.regression_decision(0.70, 0.69, 0.02) == "pass"
    assert practice.regression_decision(0.70, 0.60, 0.02) == "fail"
