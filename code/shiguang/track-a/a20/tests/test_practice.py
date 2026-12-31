"""a20 练习断言：practice.py 未实现时自动 skip；实现后按 docstring 校验。"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import practice
import resume_story

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


def _load(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def _call(fn, *args):
    try:
        return fn(*args)
    except NotImplementedError as exc:
        pytest.skip(str(exc))


def test_bullet_gaps() -> None:
    bullets = _load("resume_bad.json")["bullets"]
    gaps = _call(practice.bullet_gaps, bullets)
    reasons = {g["reason"] for g in gaps}
    assert "missing_baseline" in reasons
    assert "overclaim_marker" in reasons
    assert "role_overclaim" in reasons
    assert "missing_limitation" in reasons
    assert "unverified_without_note" in reasons
    good = _load("resume_ok.json")["bullets"]
    assert _call(practice.bullet_gaps, good) == []


def test_star_gaps() -> None:
    stars = _load("star_bad.json")["stars"]
    gaps = _call(practice.star_gaps, stars)
    reasons = {g["reason"] for g in gaps}
    assert "missing_situation" in reasons
    assert "missing_result" in reasons
    assert "short_version_mismatch" in reasons
    assert "role_overclaim" in reasons
    good = _load("star_ok.json")["stars"]
    assert _call(practice.star_gaps, good) == []


def test_followup_gaps() -> None:
    followups = _load("followups_bad.json")["followups"]
    gaps = _call(practice.followup_gaps, followups)
    reasons = {g["reason"] for g in gaps}
    assert "invalid_category" in reasons
    assert "topic_mismatch" in reasons
    assert "missing_answer" in reasons
    assert "unverified_without_note" in reasons
    good = _load("followups_ok.json")["followups"]
    assert _call(practice.followup_gaps, good) == []


def test_align_followups() -> None:
    bullets = _load("resume_ok.json")["bullets"]
    followups = _load("followups_ok.json")["followups"]
    assert _call(practice.align_followups, bullets, followups) == []
    bad_followups = _load("followups_bad.json")["followups"]
    gaps = _call(practice.align_followups, bullets, bad_followups)
    reasons = {g["reason"] for g in gaps}
    assert "bullet_ref_not_found" in reasons
    assert "evidence_not_in_bullet" in reasons


def test_combine_status() -> None:
    assert _call(practice.combine_status, ["ok", "ok"]) == "ok"
    assert _call(practice.combine_status, ["ok", "ok_with_skip"]) == "ok_with_skip"
    assert _call(practice.combine_status, ["skip", "ok"]) == "ok_with_skip"
    assert _call(practice.combine_status, ["ok", "fail"]) == "fail"
    assert _call(practice.combine_status, ["skip"]) == "skip"
    assert _call(practice.combine_status, ["ok", "fail", "ok_with_skip"]) == "fail"
    assert practice.combine_status(["ok"]) == resume_story.combine_status(["ok"])
