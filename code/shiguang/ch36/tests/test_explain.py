"""可解释性测试：分组、单条对照。"""

from __future__ import annotations

import numpy as np

from explain import feature_group, group_importance, local_compare
from predict import load_listing


def test_feature_group():
    assert feature_group("model_K87") == "型号"
    assert feature_group("model_missing") == "缺失"
    assert feature_group("condition_ord") == "成色"
    assert feature_group("usage_months") == "使用月数"
    assert feature_group("has_box") == "配件"
    assert feature_group("category_数码") == "品类"


def test_group_importance_sums():
    names = ("model_K87", "model_missing", "condition_ord", "category_数码")
    values = np.array([3.0, 1.0, 2.0, 4.0])
    groups = {row["group"]: row["importance"] for row in group_importance(names, values)}
    assert groups["型号"] == 3.0
    assert groups["缺失"] == 1.0
    assert groups["成色"] == 2.0
    assert groups["品类"] == 4.0


def test_local_compare(bundle, dataset):
    _raw, splits = dataset
    val_sold = splits.val[splits.val["sold_price"].notna()].reset_index(drop=True)
    result = local_compare(
        bundle,
        load_listing("examples/listing.json"),
        val_sold,
    )
    assert result["listing_id"] == "L0001"
    assert float(result["model_price"]) > 0
    assert float(result["baseline_price"]) > 0
    assert len(result["group_contributions"]) == 6
