"""practice.py 默认逐条 skip；填完一个 TODO 再删对应 skip。"""

from __future__ import annotations

import math

import pytest

import practice


def test_normalize_query() -> None:
    pytest.skip("TODO 1")
    assert practice.normalize_query("  九成新   机械键盘  ") == "九成新 机械键盘"


def test_expand_synonyms() -> None:
    pytest.skip("TODO 2")
    expanded = practice.expand_synonyms(["青轴", "键盘"], {"青轴": ["机械键盘"]})
    assert expanded == ["青轴", "键盘", "机械键盘"]


def test_bm25_idf() -> None:
    pytest.skip("TODO 3")
    assert practice.bm25_idf(10, 1) > practice.bm25_idf(10, 5)
    assert abs(practice.bm25_idf(10, 0) - math.log(22.0)) < 1e-9


def test_position_weight() -> None:
    pytest.skip("TODO 4")
    assert abs(practice.position_weight(1) - 1.0) < 1e-9
    assert abs(practice.position_weight(3) - 0.85**2) < 1e-9


def test_discounted_gain() -> None:
    pytest.skip("TODO 5")
    assert abs(practice.discounted_gain(3.0, 1) - 3.0) < 1e-9
    assert abs(practice.discounted_gain(3.0, 2) - 3.0 / math.log2(3)) < 1e-9
