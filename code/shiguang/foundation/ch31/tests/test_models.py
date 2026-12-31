"""集成模型测试：森林可复现、GBDT 预测有限、LightGBM 可选。"""

from __future__ import annotations

import numpy as np
import pytest
from boosting import fit_hist_regressor, fit_lgbm_regressor, lightgbm_available
from data import load_data
from features import to_arrays
from forest import fit_forest_regressor


def test_forest_reproducible() -> None:
    _, train, val, _ = load_data()
    x_train, y_train, _ = to_arrays(train)
    x_val, _, _ = to_arrays(val)
    a = fit_forest_regressor(x_train, y_train, n_estimators=30)
    b = fit_forest_regressor(x_train, y_train, n_estimators=30)
    assert np.allclose(a.predict(x_val), b.predict(x_val))


def test_hist_finite() -> None:
    _, train, val, _ = load_data()
    x_train, y_train, _ = to_arrays(train)
    x_val, _, _ = to_arrays(val)
    model = fit_hist_regressor(x_train, y_train, max_iter=30)
    assert np.isfinite(model.predict(x_val)).all()


@pytest.mark.skipif(not lightgbm_available(), reason="lightgbm 未安装；L2 可选")
def test_lightgbm_finite() -> None:
    _, train, val, _ = load_data()
    x_train, y_train, _ = to_arrays(train)
    x_val, y_val, _ = to_arrays(val)
    model = fit_lgbm_regressor(x_train, y_train, x_val, y_val, n_estimators=50)
    assert np.isfinite(model.predict(x_val)).all()
