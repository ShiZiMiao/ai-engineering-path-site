"""practice.py 默认逐条 skip；填完一个 TODO 再删对应 skip。"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import interview_prep
import practice

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


def _load(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def test_concept_gaps() -> None:
    pytest.skip("TODO 1")
    gaps = practice.concept_gaps(_load("fixture_concepts_bad.json")["concepts"])
    reasons = {(g["id"], g["reason"]) for g in gaps}
    assert ("IQ9001", "invalid_topic") in reasons
    assert ("IQ9001", "missing_one_line_conclusion") in reasons
    assert ("IQ9001", "missing_source_ref") in reasons
    assert ("IQ9002", "overclaim_marker") in reasons
    assert ("IQ9003", "unverified_without_note") in reasons
    good = _load("fixture_concepts.json")["concepts"]
    assert practice.concept_gaps(good) == []


def test_scenario_gaps() -> None:
    pytest.skip("TODO 2")
    gaps = practice.scenario_gaps(_load("fixture_scenarios_bad.json")["scenarios"])
    reasons = {(g["id"], g["reason"]) for g in gaps}
    assert ("BS9001", "invalid_scenario_type") in reasons
    assert ("BS9001", "missing_goal") in reasons
    assert ("BS9001", "missing_metric_definition") in reasons
    assert ("BS9002", "overclaim_marker") in reasons
    assert ("BS9003", "unverified_without_note") in reasons
    good = _load("fixture_scenarios.json")["scenarios"]
    assert practice.scenario_gaps(good) == []


def test_expression_gaps() -> None:
    pytest.skip("TODO 3")
    gaps = practice.expression_gaps(_load("fixture_expression_bad.json")["answers"])
    reasons = {(g["id"], g["reason"]) for g in gaps}
    assert ("EX9001", "missing_ref") in reasons
    assert ("EX9001", "too_few_steps") in reasons
    assert ("EX9001", "missing_required_step") in reasons
    assert ("EX9002", "redline_marker") in reasons
    assert ("EX9002", "unknown_step") in reasons
    assert ("EX9004", "invalid_status") in reasons
    good = _load("fixture_expression.json")["answers"]
    assert practice.expression_gaps(good) == []


def test_align_answers() -> None:
    pytest.skip("TODO 4")
    concepts = _load("fixture_concepts.json")["concepts"]
    scenarios = _load("fixture_scenarios.json")["scenarios"]
    answers = _load("fixture_expression.json")["answers"]
    assert practice.align_answers(concepts, scenarios, answers) == []
    bad = _load("fixture_expression_bad.json")["answers"]
    gaps = practice.align_answers(concepts, scenarios, bad)
    reasons = {(g["id"], g["reason"]) for g in gaps}
    assert ("EX9001", "missing_ref") in reasons
    assert ("EX9003", "ref_not_found") in reasons


def test_combine_status() -> None:
    pytest.skip("TODO 5")
    assert practice.combine_status(["ok", "ok"]) == "ok"
    assert practice.combine_status(["ok", "ok_with_skip"]) == "ok_with_skip"
    assert practice.combine_status(["skip", "ok"]) == "ok_with_skip"
    assert practice.combine_status(["ok", "fail"]) == "fail"
    assert practice.combine_status(["skip"]) == "skip"
    assert practice.combine_status(["ok", "fail", "ok_with_skip"]) == "fail"
    assert practice.combine_status(["ok"]) == interview_prep.combine_status(["ok"])
