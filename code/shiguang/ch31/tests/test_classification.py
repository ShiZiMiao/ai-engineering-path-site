"""分类同构对照测试：必须用 y_cls，不能把 sold_price 当标签。"""

from __future__ import annotations

import numpy as np
from compare import classification_rows, fit_classification_models
from data import load_data
from features import to_arrays
from trees import fit_tree_classifier


def test_tree_classifier_uses_class_label() -> None:
    _, train, val, _ = load_data()
    x_train, _, y_train = to_arrays(train)
    x_val, _, y_val = to_arrays(val)
    model = fit_tree_classifier(x_train, y_train, max_depth=3)
    assert model.n_classes_ == 2
    proba = model.predict_proba(x_val)[:, 1]
    assert proba.shape == (len(x_val),)
    assert np.isfinite(proba).all()


def test_classification_rows_have_metrics() -> None:
    _, train, val, _ = load_data()
    models = fit_classification_models(train, val)
    rows = classification_rows(val, models)
    assert "tree @ 0.500" in rows["model"].tolist()
    assert rows["f1"].notna().all()
    assert rows["roc_auc"].notna().all()
