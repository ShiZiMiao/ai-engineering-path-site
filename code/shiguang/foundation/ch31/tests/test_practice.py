"""练习测试：默认逐条 skip；填完一个 TODO，去掉对应 skip。"""

from __future__ import annotations

import numpy as np
import pytest
from practice import (
    best_threshold_gini,
    best_threshold_variance,
    gini,
    grow_stump,
    impurity_importance,
    mean_absolute_error,
    residual_update,
    shapley_two_features,
    variance,
)

X = np.array([4.0, 6.0, 9.0, 12.0, 18.0, 24.0])
Y_CLS = np.array([0, 0, 0, 1, 1, 1])
Y_REG = np.array([300.0, 290.0, 280.0, 220.0, 200.0, 180.0])


@pytest.mark.skip(reason="TODO 1")
def test_gini() -> None:
    assert gini(Y_CLS) == pytest.approx(0.5)


@pytest.mark.skip(reason="TODO 2")
def test_variance() -> None:
    assert variance(Y_REG) == pytest.approx(2191.6667, rel=1e-4)


@pytest.mark.skip(reason="TODO 3")
def test_best_threshold_gini() -> None:
    assert best_threshold_gini(X, Y_CLS) == pytest.approx(10.5)


@pytest.mark.skip(reason="TODO 4")
def test_best_threshold_variance() -> None:
    assert best_threshold_variance(X, Y_REG) == pytest.approx(10.5)


@pytest.mark.skip(reason="TODO 5")
def test_mae() -> None:
    assert mean_absolute_error(Y_REG, np.full_like(Y_REG, 245.0)) == pytest.approx(45.0)


@pytest.mark.skip(reason="TODO 6")
def test_impurity_importance() -> None:
    class Model:
        feature_importances_ = np.array([0.2, 0.3, 0.5])

    values = impurity_importance(Model(), 3)
    assert values.sum() == pytest.approx(1.0)


@pytest.mark.skip(reason="L3 TODO 7")
def test_grow_stump() -> None:
    stump = grow_stump(X.reshape(-1, 1), Y_CLS, criterion="gini")
    assert stump["threshold"] == pytest.approx(10.5)


@pytest.mark.skip(reason="L3 TODO 8")
def test_residual_update() -> None:
    pred = np.array([290.0, 290.0, 290.0, 200.0, 200.0, 200.0])
    updated = residual_update(pred, Y_REG, lr=0.1)
    assert updated[0] == pytest.approx(291.0)
    assert updated[-1] == pytest.approx(198.0)


@pytest.mark.skip(reason="L3 TODO 9")
def test_shapley_two_features() -> None:
    def predict(x: np.ndarray) -> float:
        return float(2.0 * x[0] + 3.0 * x[1])

    phi1, phi2 = shapley_two_features(predict, np.array([1.0, 1.0]), np.zeros(2))
    assert phi1 == pytest.approx(2.0)
    assert phi2 == pytest.approx(3.0)
