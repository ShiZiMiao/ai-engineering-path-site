"""practice.py 默认逐条 skip；填完一个 TODO 再删对应 skip。"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import practice
import resume_story

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


def _load(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def test_bullet_gaps() -> None:
    pytest.skip("TODO 1")
    gaps = practice.bullet_gaps(_load("fixture_resume_bad.json")["bullets"])
    reasons = {(g["id"], g["reason"]) for g in gaps}
    assert ("RB9001", "missing_baseline") in reasons
    assert ("RB9001", "missing_metric_definition") in reasons
    assert ("RB9001", "missing_window") in reasons
    assert ("RB9001", "missing_evidence") in reasons
    assert ("RB9001", "overclaim_marker") in reasons
    assert ("RB9002", "role_overclaim") in reasons
    assert ("RB9002", "missing_artifact_or_locator") in reasons
    good = _load("fixture_resume.json")["bullets"]
    assert practice.bullet_gaps(good) == []


def test_star_gaps() -> None:
    pytest.skip("TODO 2")
    gaps = practice.star_gaps(_load("fixture_star_bad.json")["stars"])
    reasons = {(g["id"], g["reason"]) for g in gaps}
    assert ("ST9001", "missing_situation") in reasons
    assert ("ST9001", "missing_evidence") in reasons
    assert ("ST9001", "missing_cannot_say") in reasons
    assert ("ST9001", "short_version_inconsistent") in reasons
    assert ("ST9002", "missing_artifact_or_locator") in reasons
    good = _load("fixture_star.json")["stars"]
    assert practice.star_gaps(good) == []


def test_followup_gaps() -> None:
    pytest.skip("TODO 3")
    gaps = practice.followup_gaps(_load("fixture_followups_bad.json")["followups"])
    reasons = {(g["id"], g["reason"]) for g in gaps}
    assert ("QA9001", "invalid_category") in reasons
    assert ("QA9001", "missing_evidence") in reasons
    assert ("QA9001", "missing_limitation") in reasons
    assert ("QA9002", "missing_answer") in reasons
    assert ("QA9002", "missing_artifact_or_locator") in reasons
    assert ("QA9002", "unverified_without_note") in reasons
    good = _load("fixture_followups.json")["followups"]
    assert practice.followup_gaps(good) == []


def test_align_followups() -> None:
    pytest.skip("TODO 4")
    bullets = _load("fixture_resume.json")["bullets"]
    followups = _load("fixture_followups.json")["followups"]
    assert practice.align_followups(bullets, followups) == []
    bad = _load("fixture_followups_bad.json")["followups"]
    gaps = practice.align_followups(bullets, bad)
    reasons = {(g["id"], g["reason"]) for g in gaps}
    assert ("QA9001", "missing_evidence") in reasons
    assert ("QA9003", "evidence_not_in_bullets") in reasons


def test_combine_status() -> None:
    pytest.skip("TODO 5")
    assert practice.combine_status(["ok", "ok"]) == "ok"
    assert practice.combine_status(["ok", "ok_with_skip"]) == "ok_with_skip"
    assert practice.combine_status(["skip", "ok"]) == "ok_with_skip"
    assert practice.combine_status(["ok", "fail"]) == "fail"
    assert practice.combine_status(["skip"]) == "skip"
    assert practice.combine_status(["ok", "fail", "ok_with_skip"]) == "fail"
    assert practice.combine_status(["ok"]) == resume_story.combine_status(["ok"])
