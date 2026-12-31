"""L3 CART 测试：构造小表的 Gini/方差与最佳分裂。"""

from __future__ import annotations

import numpy as np
from cart import best_split, gini, grow_tree, predict_tree, variance
from data import demo_table


def test_demo_gini_and_variance() -> None:
    table = demo_table()
    y_cls = table["is_deep_discount"].to_numpy(dtype=int)
    y_reg = table["sold_price"].to_numpy(dtype=float)
    assert abs(gini(y_cls) - 0.5) < 1e-12
    assert abs(variance(y_reg) - 2191.6666666666665) < 1e-9


def test_demo_best_split() -> None:
    table = demo_table()
    x = table["usage_months"].to_numpy(dtype=float).reshape(-1, 1)
    y_cls = table["is_deep_discount"].to_numpy(dtype=int)
    y_reg = table["sold_price"].to_numpy(dtype=float)
    cls_split = best_split(x, y_cls, criterion="gini")
    reg_split = best_split(x, y_reg, criterion="variance")
    assert cls_split["threshold"] == 10.5
    assert reg_split["threshold"] == 10.5


def test_grow_tree_predicts_demo() -> None:
    table = demo_table()
    x = table["usage_months"].to_numpy(dtype=float).reshape(-1, 1)
    y = table["sold_price"].to_numpy(dtype=float)
    tree = grow_tree(x, y, max_depth=1, criterion="variance")
    pred = predict_tree(tree, x)
    assert np.allclose(pred, [290.0, 290.0, 290.0, 200.0, 200.0, 200.0])
