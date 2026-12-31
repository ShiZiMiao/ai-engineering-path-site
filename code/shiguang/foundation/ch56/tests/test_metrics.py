"""Tests for metric helpers."""

from __future__ import annotations

from metrics import cohen_kappa, joint_exact, wilson_interval


def test_kappa_perfect_agreement() -> None:
    assert cohen_kappa(["a", "b", "a"], ["a", "b", "a"]) == 1.0


def test_kappa_known_small_table() -> None:
    # 10 items, observed 8/10; both raters use 5/5 split.
    a = ["x"] * 5 + ["y"] * 5
    b = ["x"] * 4 + ["y"] + ["x"] + ["y"] * 4
    kappa = cohen_kappa(a, b)
    assert 0.5 < kappa < 0.7


def test_wilson_range() -> None:
    low, high = wilson_interval(18, 60)
    assert 0.0 <= low < high <= 1.0
    assert low < 0.3 < high


def test_joint_exact_counts_empty_as_wrong() -> None:
    rows = [
        {"category": "键盘", "color": "红色", "condition": "九成新"},
        {"category": "耳机", "color": "蓝色", "condition": "八成新"},
    ]
    preds = [
        {"category": "键盘", "color": "红色", "condition": "九成新"},
        {"category": "耳机", "color": "", "condition": "八成新"},
    ]
    assert joint_exact(rows, preds) == 0.5
