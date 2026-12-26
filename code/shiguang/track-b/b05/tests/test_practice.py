"""practice.py 默认逐条 skip；填完一个 TODO 再删对应 skip。"""

from __future__ import annotations

import pytest

import practice


def test_sample_negatives() -> None:
    pytest.skip("TODO 1")
    positives = [("U001", "P001"), ("U002", "P002")]
    negatives = practice.sample_negatives(positives, [f"P{i:03d}" for i in range(1, 11)], seed=1, ratio=2)
    assert len(negatives) == 4
    expected_users = ["U001", "U001", "U002", "U002"]
    expected_pos = ["P001", "P001", "P002", "P002"]
    for (user_id, item_id), exp_user, exp_pos in zip(negatives, expected_users, expected_pos):
        assert user_id == exp_user
        assert item_id != exp_pos


def test_is_false_negative() -> None:
    pytest.skip("TODO 2")
    clicked = {"U001": {"P001"}}
    categories = {"U001": {0}}
    item_category = {"P001": 0, "P002": 0, "P003": 1}
    assert practice.is_false_negative("U001", "P001", clicked, categories, item_category) is True
    assert practice.is_false_negative("U001", "P002", clicked, categories, item_category) is True
    assert practice.is_false_negative("U001", "P003", clicked, categories, item_category) is False


def test_mean_pool() -> None:
    pytest.skip("TODO 3")
    assert practice.mean_pool([[1.0, 2.0], [3.0, 4.0]], [1, 1]) == [2.0, 3.0]
    assert practice.mean_pool([[1.0, 2.0]], [0]) == [0.0, 0.0]


def test_check_time_window() -> None:
    pytest.skip("TODO 4")
    assert practice.check_time_window([1, 2, 3], [4, 5], 0) is True
    assert practice.check_time_window([1, 2, 3], [4, 5], 1) is False


def test_mask_convert_loss() -> None:
    pytest.skip("TODO 5")
    loss = practice.mask_convert_loss([1, 0], [0.9, 0.1], [1, 0])
    assert abs(loss - 0.1053605) < 1e-4
    assert practice.mask_convert_loss([1], [0.5], [0]) == 0.0
