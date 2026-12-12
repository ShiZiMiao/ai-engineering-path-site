from __future__ import annotations

import numpy as np
import pytest
from sklearn_compare import (
    classification_metrics,
    fit_linear_sklearn,
    fit_logistic_sklearn,
    regression_metrics,
)


def test_linear_sklearn_matches_line() -> None:
    x = np.array([[1.0], [2.0], [3.0]])
    y = np.array([3.0, 5.0, 7.0])
    model = fit_linear_sklearn(x, y)
    assert model.coef_[0] == pytest.approx(2.0)
    assert model.intercept_ == pytest.approx(1.0)
    assert np.allclose(model.predict(x), y)


def test_logistic_sklearn_separates_simple_data() -> None:
    x = np.array([[-2.0], [-1.0], [1.0], [2.0]])
    y = np.array([0, 0, 1, 1])
    model = fit_logistic_sklearn(x, y, c_value=1e6)
    pred = model.predict(x)
    assert np.all(pred == y)


def test_regression_metrics_known() -> None:
    y = np.array([100.0, 200.0, 300.0, 400.0])
    pred = np.array([110.0, 190.0, 330.0, 380.0])
    result = regression_metrics(y, pred)
    assert result["mae"] == pytest.approx(17.5)
    assert result["rmse"] == pytest.approx(np.sqrt(375.0))
    assert result["r2"] == pytest.approx(0.97)


def test_classification_metrics_known() -> None:
    y = np.array([1, 1, 0, 0])
    proba = np.array([0.9, 0.4, 0.6, 0.1])
    result = classification_metrics(y, proba, threshold=0.5)
    assert result["accuracy"] == pytest.approx(0.5)
    assert result["precision"] == pytest.approx(0.5)
    assert result["recall"] == pytest.approx(0.5)
    assert result["f1"] == pytest.approx(0.5)
    assert result["roc_auc"] == pytest.approx(0.75)
