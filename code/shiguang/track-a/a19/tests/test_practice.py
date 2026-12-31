"""a19 练习断言：practice.py 未实现时自动 skip；实现后按 docstring 校验。"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import launch_review
import practice

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


def _load(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def _call(fn, *args):
    try:
        return fn(*args)
    except NotImplementedError as exc:
        pytest.skip(str(exc))


def test_checklist_gaps() -> None:
    items = _load("launch_plan_bad.json")["items"]
    gaps = _call(practice.checklist_gaps, items)
    reasons = {g["reason"] for g in gaps}
    assert "pending_not_closed" in reasons
    assert "done_without_evidence" in reasons
    assert "na_without_reason" in reasons
    assert "missing_owner" in reasons
    good = _load("launch_plan_ok.json")["items"]
    assert _call(practice.checklist_gaps, good) == []


def test_retro_action_gaps() -> None:
    actions = _load("retro_bad.json")["action_items"]
    gaps = _call(practice.retro_action_gaps, actions)
    reasons = {g["reason"] for g in gaps}
    assert "missing_owner" in reasons
    assert "missing_due" in reasons
    assert "missing_verification" in reasons
    assert "closed_without_verification" in reasons
    good = _load("retro_ok.json")["action_items"]
    assert _call(practice.retro_action_gaps, good) == []


def test_claim_gaps() -> None:
    claim = _load("claims_bad.json")["claims"][0]
    gaps = _call(practice.claim_gaps, claim)
    reasons = {g["reason"] for g in gaps}
    assert "missing_evidence" in reasons
    assert "missing_limitation" in reasons
    assert "missing_cannot_say" in reasons
    unverified = _load("claims_bad.json")["claims"][2]
    assert "unverified_without_note" in {g["reason"] for g in _call(practice.claim_gaps, unverified)}
    good = _load("claims_ok.json")["claims"][0]
    assert _call(practice.claim_gaps, good) == []


def test_portfolio_gaps() -> None:
    data = _load("portfolio_bad.json")
    gaps = _call(practice.portfolio_gaps, data["entries"], data["project_story"])
    reasons = {g["reason"] for g in gaps}
    assert "missing_slot" in reasons
    assert "missing_local_run_steps" in reasons
    assert "missing_approach_tradeoff" in reasons
    good = _load("portfolio_ok.json")
    assert _call(practice.portfolio_gaps, good["entries"], good["project_story"]) == []


def test_combine_status() -> None:
    assert _call(practice.combine_status, ["ok", "ok"]) == "ok"
    assert _call(practice.combine_status, ["ok", "ok_with_skip"]) == "ok_with_skip"
    assert _call(practice.combine_status, ["skip", "ok"]) == "ok_with_skip"
    assert _call(practice.combine_status, ["ok", "fail"]) == "fail"
    assert _call(practice.combine_status, ["skip"]) == "skip"
    assert _call(practice.combine_status, ["ok", "fail", "ok_with_skip"]) == "fail"
    assert practice.combine_status(["ok"]) == launch_review.combine_status(["ok"])
