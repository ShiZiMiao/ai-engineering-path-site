from __future__ import annotations

import pytest
import torch

import practice


def test_shift_for_lm() -> None:
    pytest.skip("TODO 1：实现下一 token 的输入/目标错位")
    inputs, targets = practice.shift_for_lm([1, 2, 3, 4])
    assert inputs == [1, 2, 3]
    assert targets == [2, 3, 4]


def test_cross_entropy() -> None:
    pytest.skip("TODO 2：实现单 token 交叉熵")
    logits = torch.tensor([0.0, 10.0])
    assert float(practice.cross_entropy_from_logits(logits, 1)) < 1e-3


def test_perplexity() -> None:
    pytest.skip("TODO 3：实现 perplexity")
    assert abs(practice.perplexity(0.0) - 1.0) < 1e-9


def test_fit_power_law() -> None:
    pytest.skip("TODO 4：实现 log-log 拟合")
    slope, intercept = practice.fit_power_law([(1.0, 10.0), (10.0, 5.0)])
    assert slope < 0
    assert intercept > 0


def test_mixture_counts() -> None:
    pytest.skip("TODO 5：实现配比计数")
    counts = practice.mixture_counts({"a": 0.9, "b": 0.1}, 100)
    assert sum(counts.values()) == 100
    assert counts["a"] > counts["b"]


def test_top1_expert() -> None:
    pytest.skip("TODO 6：实现 top-1 路由")
    logits = torch.tensor([[1.0, 3.0, 2.0], [9.0, 0.0, 1.0]])
    assert practice.top1_expert(logits).tolist() == [1, 0]


def test_active_parameter_count() -> None:
    pytest.skip("TODO 7：计算激活参数")
    assert practice.active_parameter_count(10, 100, 4, 1) == 110
    assert practice.active_parameter_count(10, 100, 4, 2) == 210


def test_leak_fraction() -> None:
    pytest.skip("TODO 8：实现 n-gram 污染检查")
    assert practice.leak_fraction(["a b c"], ["a b c"], n=3) == 1.0


def test_two_dimensional_fit_plan() -> None:
    pytest.skip("TODO 9（L3）：设计 2D scaling 拟合")
    assert len(practice.two_dimensional_fit_plan()) >= 3


def test_top2_routing_plan() -> None:
    pytest.skip("TODO 10（L3）：设计 top-2 路由实验")
    assert len(practice.top2_routing_plan()) >= 3


def test_moe_training_plan() -> None:
    pytest.skip("TODO 11（L3）：设计 tiny MoE 训练")
    assert len(practice.moe_training_plan()) >= 3


def test_canary_plan() -> None:
    pytest.skip("TODO 12（L3）：设计 canary 检查")
    assert len(practice.canary_plan()) >= 3
