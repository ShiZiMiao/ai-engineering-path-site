"""SHAP 测试：可加性；未安装时 skip，不伪装通过。"""

from __future__ import annotations

import pytest

pytest.importorskip("shap")

from data import load_data  # noqa: E402
from features import FEATURE_NAMES, to_arrays  # noqa: E402
from forest import fit_forest_regressor  # noqa: E402
from shap_explain import (  # noqa: E402
    additivity_error,
    global_importance,
    make_explainer,
    shap_frame,
)


def test_shap_additivity_and_global() -> None:
    _, train, val, _ = load_data()
    x_train, y_train, _ = to_arrays(train)
    x_val, _, _ = to_arrays(val)
    model = fit_forest_regressor(x_train, y_train, n_estimators=30)
    explainer = make_explainer(model)
    values = shap_frame(explainer, x_val, FEATURE_NAMES)
    assert values.shape == (len(x_val), len(FEATURE_NAMES))
    assert additivity_error(model, explainer, x_val, values) < 1e-4
    global_frame = global_importance(values)
    assert len(global_frame) == len(FEATURE_NAMES)
