"""C15 练习断言：practice.py 未实现时自动 skip（不是环境问题）。"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import practice  # noqa: E402


def test_practice_bullet_gaps():
    try:
        gaps = practice.bullet_gaps(
            [
                {
                    "bullet_id": "CR0001",
                    "baseline": "",
                    "metric_definition": "口径 v2",
                    "window": "7 天",
                    "evidence": [{"artifact": "a.md", "locator": "x"}],
                    "role": "独立完成评测",
                    "status": "verified",
                    "unverified_note": "",
                },
                {
                    "bullet_id": "CR0002",
                    "baseline": "A",
                    "metric_definition": "口径 v2",
                    "window": "7 天",
                    "evidence": [{"artifact": "a.md", "locator": ""}],
                    "role": "独立搭建团队项目",
                    "status": "unverified",
                    "unverified_note": "",
                },
            ]
        )
        assert "missing_baseline" in gaps
        assert "missing_artifact_or_locator" in gaps
        assert "role_overclaim" in gaps
        assert "unverified_without_note" in gaps
    except NotImplementedError as exc:
        pytest.skip(str(exc))


def test_practice_star_gaps():
    try:
        gaps = practice.star_gaps(
            [
                {
                    "situation": "S",
                    "task": "",
                    "action": "A",
                    "result": "R",
                    "limitation": "L",
                    "evidence": [{"artifact": "a.md", "locator": "x"}],
                    "short_version_consistent": False,
                    "short_conclusion": "x",
                    "long_conclusion": "y",
                }
            ]
        )
        assert "missing_task" in gaps
        assert "short_version_mismatch" in gaps
        ok = practice.star_gaps(
            [
                {
                    "situation": "S",
                    "task": "T",
                    "action": "A",
                    "result": "R",
                    "limitation": "L",
                    "evidence": [{"artifact": "a.md", "locator": "x"}],
                    "short_version_consistent": True,
                    "short_conclusion": "同",
                    "long_conclusion": "同",
                    "learning": "不检查",
                }
            ]
        )
        assert ok == []
    except NotImplementedError as exc:
        pytest.skip(str(exc))


def test_practice_followup_gaps():
    try:
        gaps = practice.followup_gaps(
            [
                {
                    "category": "unknown",
                    "question": "",
                    "answer": "答",
                    "limitation": "L",
                    "evidence": [{"artifact": "a.md", "locator": "x"}],
                    "status": "unverified",
                    "unverified_note": "",
                }
            ]
        )
        assert "invalid_category" in gaps
        assert "missing_question" in gaps
        assert "unverified_without_note" in gaps
    except NotImplementedError as exc:
        pytest.skip(str(exc))


def test_practice_align_followups():
    try:
        bullets = [
            {"bullet_id": "CR0001", "evidence": [{"artifact": "a.md", "locator": "x"}]},
        ]
        followups = [
            {"followup_id": "CF0001", "bullet_ref": "CR0001", "evidence": [{"artifact": "a.md", "locator": "x"}]},
            {"followup_id": "CF0002", "bullet_ref": "CR0001", "evidence": [{"artifact": "b.md", "locator": "y"}]},
            {"followup_id": "CF0003", "bullet_ref": "CR9999", "evidence": [{"artifact": "a.md", "locator": "x"}]},
        ]
        gaps = practice.align_followups(bullets, followups)
        assert gaps == ["CF0002:evidence_not_aligned", "CF0003:orphan_bullet_ref"]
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
