"""practice.py 默认逐条 skip；填完一个 TODO 再删对应 skip。"""

from __future__ import annotations

import pytest

import practice


def test_stage_metric() -> None:
    pytest.skip("TODO 1")
    assert practice.stage_metric("recall")


def test_explain_offline_online_gap() -> None:
    pytest.skip("TODO 2")
    assert len(practice.explain_offline_online_gap()) >= 3


def test_bandit_explore_ratio() -> None:
    pytest.skip("TODO 3")
    assert practice.bandit_explore_ratio([1, 1, 5, 10]) == pytest.approx(0.5)


def test_choose_rerank() -> None:
    pytest.skip("TODO 4")
    picked = practice.choose_rerank(["P1", "P2", "P3"], 1, {"P1": 0, "P2": 0, "P3": 1})
    assert picked == ["P1", "P3"]


def test_describe_gap() -> None:
    pytest.skip("TODO 5")
    report = {"stage_hit_rate": {"recall": 0.8, "final": 0.3}}
    assert practice.describe_gap(report) == "stage_gap"
