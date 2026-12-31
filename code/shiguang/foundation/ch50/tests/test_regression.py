"""Checks for the v1/v2 comparison and the guardrail decision."""

from __future__ import annotations

import evaldata
import regression
import systems


def _weights() -> dict[str, float]:
    return {"format": 0.2, "fact": 0.4, "length": 0.2, "coverage": 0.2}


def test_v2_has_higher_overall_but_lower_fact() -> None:
    items = evaldata.build_items(count=240, seed=2071)
    outputs = systems.build_outputs(items, seed=2072)
    _, summary = regression.compare(items, outputs, _weights())
    v1 = summary["v1"]
    v2 = summary["v2"]
    assert isinstance(v1, dict)
    assert isinstance(v2, dict)
    assert v2["overall"] > v1["overall"]
    assert v2["coverage"] > v1["coverage"]
    assert v2["fact"] < v1["fact"]
    assert v2["pass_all"] > v1["pass_all"]


def test_guardrail_vetoes_despite_higher_overall() -> None:
    items = evaldata.build_items(count=240, seed=2071)
    outputs = systems.build_outputs(items, seed=2072)
    _, summary = regression.compare(items, outputs, _weights())
    assert summary["decision"] == "rollback"
    report = regression.format_report(summary)
    assert "rollback" in report
    assert "fact" in report


def test_guardrail_removal_changes_decision() -> None:
    items = evaldata.build_items(count=240, seed=2071)
    outputs = systems.build_outputs(items, seed=2072)
    _, summary = regression.compare(items, outputs, _weights(), guardrails=())
    assert summary["decision"] in {"ship", "hold"}
