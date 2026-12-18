"""树模型测试：深度、叶节点、规则与深度曲线。"""

from __future__ import annotations

import numpy as np
from data import load_data
from features import FEATURE_NAMES, to_arrays
from trees import depth_curve, fit_tree_regressor, rules_text, tree_size


def test_tree_depth_and_rules() -> None:
    _, train, val, _ = load_data()
    x_train, y_train, _ = to_arrays(train)
    x_val, y_val, _ = to_arrays(val)
    model = fit_tree_regressor(x_train, y_train, max_depth=3, min_samples_leaf=8)
    size = tree_size(model)
    assert size["depth"] <= 3
    assert size["leaves"] >= 1
    assert np.isfinite(model.predict(x_val)).all()
    text = rules_text(model, FEATURE_NAMES)
    assert "|---" in text


def test_depth_curve_rows() -> None:
    _, train, val, _ = load_data()
    x_train, y_train, _ = to_arrays(train)
    x_val, y_val, _ = to_arrays(val)
    curve = depth_curve(x_train, y_train, x_val, y_val, depths=(1, 2, 3))
    assert len(curve) == 3
    assert set(curve.columns) == {"max_depth", "train_mae", "val_mae", "leaves"}
