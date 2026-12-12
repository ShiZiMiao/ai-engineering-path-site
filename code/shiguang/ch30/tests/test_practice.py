from __future__ import annotations

import numpy as np
import practice
import pytest


@pytest.mark.skip(reason="练习默认 skip；填完 TODO 后去掉")
def test_todo_1_linear_gradient() -> None:
    grad_w, grad_b = practice.linear_gradient([1.0, 2.0, 3.0], [3.0, 5.0, 8.0], 2.0, 1.0)
    assert grad_w == pytest.approx(-2.0)
    assert grad_b == pytest.approx(-2.0 / 3.0)


@pytest.mark.skip(reason="练习默认 skip；填完 TODO 后去掉")
def test_todo_2_sigmoid() -> None:
    values = practice.sigmoid(np.array([-1.0, 0.0, 1.0]))
    assert np.allclose(values, [0.268941, 0.5, 0.731059], atol=1e-6)


@pytest.mark.skip(reason="练习默认 skip；填完 TODO 后去掉")
def test_todo_3_cross_entropy() -> None:
    y = np.array([0.0, 0.0, 1.0])
    p = np.array([0.268941, 0.5, 0.731059])
    assert practice.cross_entropy(y, p) == pytest.approx(0.4399, abs=1e-3)


@pytest.mark.skip(reason="练习默认 skip；填完 TODO 后去掉")
def test_todo_4_logistic_gradient() -> None:
    grad_w, grad_b = practice.logistic_gradient([-1.0, 0.0, 1.0], [0.0, 0.0, 1.0], 1.0, 0.0)
    assert grad_w == pytest.approx(-0.179294, abs=1e-6)
    assert grad_b == pytest.approx(1.0 / 6.0, abs=1e-6)


@pytest.mark.skip(reason="练习默认 skip；填完 TODO 后去掉")
def test_todo_5_standardize() -> None:
    train_scaled, other_scaled = practice.standardize([1.0, 2.0, 3.0], [4.0])
    assert np.allclose(train_scaled, [-1.224745, 0.0, 1.224745], atol=1e-5)
    assert np.allclose(other_scaled, [2.449490], atol=1e-5)


@pytest.mark.skip(reason="练习默认 skip；填完 TODO 后去掉")
def test_todo_6_classification_metrics() -> None:
    result = practice.classification_metrics([1, 1, 0, 0], [0.9, 0.4, 0.6, 0.1], threshold=0.5)
    assert result["accuracy"] == pytest.approx(0.5)
    assert result["precision"] == pytest.approx(0.5)
    assert result["recall"] == pytest.approx(0.5)
    assert result["f1"] == pytest.approx(0.5)


@pytest.mark.skip(reason="L3 默认 skip；填完 TODO 后去掉")
def test_todo_7_closed_form() -> None:
    weights = practice.closed_form_weights([1.0, 2.0, 3.0], [3.0, 5.0, 7.0])
    assert np.allclose(weights, [1.0, 2.0], atol=1e-8)


@pytest.mark.skip(reason="L3 默认 skip；填完 TODO 后去掉")
def test_todo_8_stable_cross_entropy() -> None:
    value = practice.stable_cross_entropy([0.0, 0.0, 1.0], [-1.0, 0.0, 1.0])
    assert value == pytest.approx(0.4399, abs=1e-3)


@pytest.mark.skip(reason="L3 默认 skip；填完 TODO 后去掉")
def test_todo_9_l2_gradient() -> None:
    grad = practice.l2_gradient([1.0, 2.0, 3.0], 0.1)
    assert np.allclose(grad, [0.1, 0.2, 0.3])
