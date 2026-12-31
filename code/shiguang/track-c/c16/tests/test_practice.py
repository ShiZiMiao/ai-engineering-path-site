"""C16 练习断言：practice.py 未实现时自动 skip（不是环境问题）。"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import practice  # noqa: E402


def test_practice_concept_gaps():
    try:
        gaps = practice.concept_gaps(
            [
                {
                    "question_id": "TQ0001",
                    "topic": "unknown_topic",
                    "question": "问",
                    "one_line_conclusion": "",
                    "mechanism_example": "机制",
                    "training_landing": "落点",
                    "pitfall": "坑",
                    "boundary": "边界",
                    "source_ref": "C7 分布式训练基础",
                    "status": "unverified",
                    "unverified_note": "",
                }
            ]
        )
        assert "invalid_topic" in gaps
        assert "missing_one_line_conclusion" in gaps
        assert "unverified_without_note" in gaps
    except NotImplementedError as exc:
        pytest.skip(str(exc))


def test_practice_scenario_gaps():
    try:
        gaps = practice.scenario_gaps(
            [
                {
                    "scenario_type": "unknown_scenario",
                    "goal": "",
                    "constraints": "约束",
                    "metric_definition": "口径",
                    "baseline": "基线",
                    "guardrail": "",
                    "boundary": "边界",
                    "status": "answered",
                    "unverified_note": "",
                }
            ]
        )
        assert "invalid_scenario_type" in gaps
        assert "missing_goal" in gaps
        assert "missing_guardrail" in gaps
    except NotImplementedError as exc:
        pytest.skip(str(exc))


def test_practice_expression_gaps():
    try:
        gaps = practice.expression_gaps(
            [
                {
                    "ref": "",
                    "steps": ["conclusion", "unknown_step", "boundary"],
                    "conclusion": "结论",
                    "mechanism_or_evidence": "机制",
                    "limitation": "限定",
                    "status": "unverified",
                    "unverified_note": "",
                }
            ]
        )
        assert "missing_ref" in gaps
        assert "too_few_steps" in gaps
        assert "unknown_step" in gaps
        assert "missing_required_step:mechanism" in gaps
        assert "unverified_without_note" in gaps
    except NotImplementedError as exc:
        pytest.skip(str(exc))


def test_practice_align_answers():
    try:
        concepts = [{"question_id": "TQ0001"}]
        scenarios = [{"scenario_id": "SC0001"}]
        answers = [
            {"answer_id": "AN0001", "ref": "TQ0001", "steps": ["clarify", "conclusion", "mechanism", "boundary"]},
            {"answer_id": "AN0002", "ref": "SC0001", "steps": ["conclusion", "mechanism", "evidence", "boundary"]},
            {"answer_id": "AN0003", "ref": "XX9999", "steps": ["conclusion", "evidence", "boundary", "clarify"]},
        ]
        gaps = practice.align_answers(concepts, scenarios, answers)
        assert gaps == ["AN0003:orphan_ref", "AN0003:missing_required_step:mechanism"]
    except NotImplementedError as exc:
        pytest.skip(str(exc))


def test_practice_combine_status():
    try:
        assert practice.combine_status(["ok", "ok"]) == "ok"
        assert practice.combine_status(["ok", "ok_with_skip"]) == "ok_with_skip"
        assert practice.combine_status(["ok", "fail", "ok_with_skip"]) == "fail"
        with pytest.raises(ValueError):
            practice.combine_status([])
        with pytest.raises(ValueError):
            practice.combine_status(["done"])
    except NotImplementedError as exc:
        pytest.skip(str(exc))
