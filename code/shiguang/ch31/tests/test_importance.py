"""重要性测试：不纯度归一化、置换结果形状。"""

from __future__ import annotations

import numpy as np
from data import load_data
from features import FEATURE_NAMES, to_arrays
from forest import fit_forest_regressor
from importance import impurity_importance, permutation_scores


def test_impurity_sums_to_one() -> None:
    _, train, _, _ = load_data()
    x_train, y_train, _ = to_arrays(train)
    model = fit_forest_regressor(x_train, y_train, n_estimators=20)
    frame = impurity_importance(model, FEATURE_NAMES)
    assert len(frame) == len(FEATURE_NAMES)
    assert abs(float(frame["impurity"].sum()) - 1.0) < 1e-9


def test_permutation_shape() -> None:
    _, train, val, _ = load_data()
    x_train, y_train, _ = to_arrays(train)
    x_val, y_val, _ = to_arrays(val)
    model = fit_forest_regressor(x_train, y_train, n_estimators=20)
    frame = permutation_scores(
        model,
        x_val,
        y_val,
        FEATURE_NAMES,
        n_repeats=3,
    )
    assert len(frame) == len(FEATURE_NAMES)
    assert np.isfinite(frame["permutation_mean"]).all()
    # 置换重要性可以为负：打乱后模型反而更好，说明该列噪声大。
