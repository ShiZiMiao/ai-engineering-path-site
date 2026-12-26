"""practice.py 默认逐条 skip；填完一个 TODO 再删对应 skip。"""

from __future__ import annotations

import pytest

import practice
from registry import FeatureDefinition


def test_recommend_mode() -> None:
    pytest.skip("TODO 1")
    assert practice.recommend_mode(3600) == "streaming"
    assert practice.recommend_mode(86400) == "batch"


def test_skew_causes() -> None:
    pytest.skip("TODO 2")
    assert len(practice.skew_causes()) >= 3


def test_count_in_window() -> None:
    pytest.skip("TODO 3")
    assert practice.count_in_window([100, 200, 300, 400], 300, 100) == 2


def test_validate_definition() -> None:
    pytest.skip("TODO 4")
    good = FeatureDefinition(
        name="x",
        entity="user",
        value_type="int",
        window_seconds=60,
        event_types=("click",),
        default=0,
        ttl_seconds=60,
        refresh="streaming",
        version="v1",
        owner="team",
    )
    assert practice.validate_definition(good) == []


def test_pick_snapshot() -> None:
    pytest.skip("TODO 5")
    snapshots = {"S1": {"values": {"a": 1}, "at": 10}}
    assert practice.pick_snapshot("S1", snapshots)["values"] == {"a": 1}
