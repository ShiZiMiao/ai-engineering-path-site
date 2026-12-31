"""a21 练习断言：practice.py 未实现时自动 skip；实现后按 docstring 校验。"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import practice

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


def _load(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def _call(fn, *args):
    try:
        return fn(*args)
    except NotImplementedError as exc:
        pytest.skip(str(exc))


def test_concept_gaps() -> None:
    concepts = _load("concepts_bad.json")["concepts"]
    gaps = _call(practice.concept_gaps, concepts)
    reasons = {g["reason"] for g in gaps}
    assert "invalid_topic" in reasons
    assert "missing_one_line_conclusion" in reasons
    assert "overclaim_marker" in reasons
    assert "unverified_without_note" in reasons
    good = _load("concepts_ok.json")["concepts"]
    assert _call(practice.concept_gaps, good) == []


def test_scenario_gaps() -> None:
    scenarios = _load("scenarios_bad.json")["scenarios"]
    gaps = _call(practice.scenario_gaps, scenarios)
    reasons = {g["reason"] for g in gaps}
    assert "invalid_scenario_type" in reasons
    assert "missing_goal" in reasons
    assert "overclaim_marker" in reasons
    assert "unverified_without_note" in reasons
    good = _load("scenarios_ok.json")["scenarios"]
    assert _call(practice.scenario_gaps, good) == []


def test_expression_gaps() -> None:
    answers = _load("expression_bad.json")["answers"]
    gaps = _call(practice.expression_gaps, answers)
    reasons = {g["reason"] for g in gaps}
    assert "missing_ref" in reasons
    assert "too_few_steps" in reasons
    assert "unknown_step" in reasons
    assert "redline_marker" in reasons
    assert "unverified_without_note" in reasons
    good = _load("expression_ok.json")["answers"]
    assert _call(practice.expression_gaps, good) == []


def test_align_answers() -> None:
    concepts = _load("concepts_ok.json")["concepts"]
    scenarios = _load("scenarios_ok.json")["scenarios"]
    answers = _load("expression_ok.json")["answers"]
    assert _call(practice.align_answers, concepts, scenarios, answers) == []
    bad_answers = _load("expression_bad.json")["answers"]
    gaps = _call(practice.align_answers, concepts, scenarios, bad_answers)
    ids = {g["id"] for g in gaps}
    assert {"EQ9001", "EQ9003"} <= ids
    assert all(g["reason"] == "ref_not_found" for g in gaps)


def test_combine_status() -> None:
    assert _call(practice.combine_status, ["ok", "ok"]) == "ok"
    assert _call(practice.combine_status, ["ok", "ok_with_skip"]) == "ok_with_skip"
    assert _call(practice.combine_status, ["skip", "ok"]) == "ok_with_skip"
    assert _call(practice.combine_status, ["ok", "fail"]) == "fail"
    assert _call(practice.combine_status, ["skip"]) == "skip"
