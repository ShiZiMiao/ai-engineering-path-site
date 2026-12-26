"""practice.py 默认逐条 skip；填完一个 TODO 再删对应 skip。"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import launch_review
import practice

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


def test_checklist_gaps() -> None:
    pytest.skip("TODO 1")
    items = json.loads((FIXTURES / "fixture_launch_plan_bad.json").read_text(encoding="utf-8"))["items"]
    gaps = practice.checklist_gaps(items)
    reasons = {g["reason"] for g in gaps}
    assert "pending_not_closed" in reasons
    assert "done_without_evidence" in reasons
    assert "na_without_reason" in reasons
    good = json.loads((FIXTURES / "fixture_launch_plan.json").read_text(encoding="utf-8"))["items"]
    assert practice.checklist_gaps(good) == []


def test_retro_action_gaps() -> None:
    pytest.skip("TODO 2")
    actions = json.loads((FIXTURES / "fixture_retro_bad.json").read_text(encoding="utf-8"))["action_items"]
    gaps = practice.retro_action_gaps(actions)
    reasons = {g["reason"] for g in gaps}
    assert "missing_owner" in reasons
    assert "closed_without_verification" in reasons
    good = json.loads((FIXTURES / "fixture_retro.json").read_text(encoding="utf-8"))["action_items"]
    assert practice.retro_action_gaps(good) == []


def test_claim_gaps() -> None:
    pytest.skip("TODO 3")
    claim = json.loads((FIXTURES / "fixture_claims_bad.json").read_text(encoding="utf-8"))["claims"][0]
    gaps = practice.claim_gaps(claim)
    reasons = {g["reason"] for g in gaps}
    assert "missing_evidence" in reasons
    assert "missing_limitation" in reasons
    good = json.loads((FIXTURES / "fixture_claims.json").read_text(encoding="utf-8"))["claims"][0]
    assert practice.claim_gaps(good) == []


def test_portfolio_gaps() -> None:
    pytest.skip("TODO 4")
    data = json.loads((FIXTURES / "fixture_portfolio_bad.json").read_text(encoding="utf-8"))
    gaps = practice.portfolio_gaps(data["entries"], data["project_story"])
    reasons = {g["reason"] for g in gaps}
    assert "missing_slot" in reasons
    assert "missing_local_run_steps" in reasons
    assert "missing_approach_tradeoff" in reasons
    good = json.loads((FIXTURES / "fixture_portfolio.json").read_text(encoding="utf-8"))
    assert practice.portfolio_gaps(good["entries"], good["project_story"]) == []


def test_combine_status() -> None:
    pytest.skip("TODO 5")
    assert practice.combine_status(["ok", "ok"]) == "ok"
    assert practice.combine_status(["ok", "ok_with_skip"]) == "ok_with_skip"
    assert practice.combine_status(["skip", "ok"]) == "ok_with_skip"
    assert practice.combine_status(["ok", "fail"]) == "fail"
    assert practice.combine_status(["skip"]) == "skip"
    assert practice.combine_status(["ok", "fail", "ok_with_skip"]) == "fail"
    assert practice.combine_status(["ok"]) == launch_review.combine_status(["ok"])
