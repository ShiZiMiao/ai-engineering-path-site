"""practice.py 默认逐条 skip；填完一个 TODO 再删对应 skip。"""

from __future__ import annotations

import pytest

import catalog
import data
import governance
import practice


def test_validate_definition() -> None:
    pytest.skip("TODO 1")
    fixture = data.generate()
    for definition in fixture.definitions:
        assert practice.validate_definition(definition) == catalog.validate_definition(definition)
    broken = dict(fixture.definitions[1])
    broken["denominator"] = None
    assert "rate_requires_denominator" in practice.validate_definition(broken)


def test_comparable_status() -> None:
    pytest.skip("TODO 2")
    assert practice.comparable_status("v1", "v1", None) == "ok"
    assert practice.comparable_status("v1", "v1", "tracking_gap") == "data_gap"
    assert practice.comparable_status("v1", "v2", None) == "not_comparable"
    assert practice.comparable_status(None, "v1", None) == "ok"


def test_decompose_ratio_change() -> None:
    pytest.skip("TODO 3")
    result = practice.decompose_ratio_change(100, 1000, 120, 1200)
    assert abs(result["delta"] - 0.0) < 1e-12
    assert abs(result["numerator_contribution"] + result["denominator_contribution"] - result["delta"]) < 1e-12
    same = practice.decompose_ratio_change(50, 500, 50, 500)
    assert abs(same["numerator_contribution"] + same["denominator_contribution"]) < 1e-12
    changed = practice.decompose_ratio_change(100, 1000, 130, 1000)
    assert abs(changed["numerator_contribution"] + changed["denominator_contribution"] - changed["delta"]) < 1e-12


def test_cumulative_lift() -> None:
    pytest.skip("TODO 4")
    assert abs(practice.cumulative_lift([0.15, 0.12, 0.11], [0.10, 0.10, 0.10]) - 0.08) < 1e-12
    assert practice.cumulative_lift([], []) == 0.0
    with pytest.raises(ValueError):
        practice.cumulative_lift([0.1], [0.1, 0.2])


def test_governance_issues() -> None:
    pytest.skip("TODO 5")
    fixture = data.generate()
    result = practice.governance_issues(fixture.experiments)
    reference = governance.check_registry(fixture)
    assert set(result["missing_reports"]) == set(reference["missing_reports"])
    assert len(result["invalid_transitions"]) == len(reference["invalid_transitions"])
    assert practice.governance_issues([]) == {"missing_reports": [], "invalid_transitions": []}
