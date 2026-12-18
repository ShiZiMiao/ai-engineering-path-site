"""预测层测试：阈值、T1/T2 输出、越界回退与输入校验。"""

from __future__ import annotations

import json

import numpy as np
import pytest

from artifacts import PriceBundle
from baseline import score_risk
from predict import (
    apply_review_threshold,
    load_listing,
    predict_t1,
    predict_t2,
    threshold_from_capacity,
)


class _HighModel:
    def predict(self, x):
        return np.full(len(x), 1_000_000.0)


def test_threshold_from_capacity():
    scores = np.array([0.1, 0.2, 0.3, 0.4])
    assert threshold_from_capacity(scores, 0.25) == 0.4
    selected = apply_review_threshold(scores, 0.4)
    assert selected.tolist() == [False, False, False, True]


def test_predict_t1(bundle):
    listing = load_listing("examples/listing.json")
    result = predict_t1(bundle, listing)
    assert result["task"] == "t1"
    assert float(result["reference_price"]) > 0
    assert result["model_version"] == "t1-hist-v1"
    assert result["fallback"] is False


def test_predict_t1_fallback(bundle):
    listing = load_listing("examples/listing.json")
    broken = PriceBundle(
        model=_HighModel(),
        stats=bundle.stats,
        baseline=bundle.baseline,
        meta={"train_price_max": 100.0},
    )
    result = predict_t1(broken, listing)
    assert result["fallback"] is True
    assert result["reason"] == "out_of_range"
    loose = predict_t1(broken, listing, fallback_multiplier=1e9)
    assert loose["fallback"] is False


def test_predict_t2(dataset, bundle):
    _raw, splits = dataset
    scores = score_risk(splits.val, bundle.baseline)
    threshold = threshold_from_capacity(scores, 0.05)
    listing = load_listing("examples/listing.json")
    result = predict_t2(bundle, listing, threshold)
    assert result["task"] == "t2"
    assert 0.0 <= float(result["risk_score"]) <= 10.0
    assert isinstance(result["review"], bool)
    assert result["recommendation"] in {"建议人工复核", "暂不送复核"}
    assert result["rule_version"] == "t2-rule-v1"


def test_load_listing_requires_category(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text(json.dumps({"model": "K87", "listed_price": 100}), encoding="utf-8")
    with pytest.raises(ValueError):
        load_listing(path)


def test_load_listing_rejects_unknown_category(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text(
        json.dumps({"category": "未知", "listed_price": 100}),
        encoding="utf-8",
    )
    with pytest.raises(ValueError):
        load_listing(path)


def test_load_listing_requires_listed_price(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text(json.dumps({"category": "数码"}), encoding="utf-8")
    with pytest.raises(ValueError):
        load_listing(path)
