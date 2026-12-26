"""Tests for the proxy metrics."""

from __future__ import annotations

from metrics import accuracy, confusion, diversity, joint_accuracy


def test_accuracy_and_confusion() -> None:
    y_true = [0, 1, 1, 0]
    y_pred = [0, 0, 1, 1]
    assert accuracy(y_true, y_pred) == 0.5
    assert confusion(y_true, y_pred, 2) == [[1, 1], [1, 1]]
    assert joint_accuracy([(0, 0), (1, 1)], [(0, 0), (1, 0)]) == 0.5


def test_diversity() -> None:
    same = diversity([(0, 0, 0)] * 4)
    mixed = diversity([(0, 0, 0), (1, 1, 1), (0, 0, 0), (1, 1, 1)])
    assert same["unique_ratio"] == 0.25
    assert same["entropy"] == 0.0
    assert mixed["unique_ratio"] == 0.5
    assert mixed["entropy"] > 0
