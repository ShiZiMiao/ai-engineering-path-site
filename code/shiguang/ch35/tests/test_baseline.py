"""基线：别名/价格解析、分层中位数回退、风险分与延迟基准。"""

from __future__ import annotations

import math

import pandas as pd
import pytest

from baseline import (
    benchmark_latency,
    fit_price_baseline,
    normalize_category,
    normalize_condition,
    parse_price,
    risk_score_one,
)


def _train_frame() -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for i in range(25):
        rows.append(
            {
                "listing_id": f"A{i:02d}",
                "category": "数码",
                "model": "K87",
                "condition": "九成新",
                "usage_months": 6,
                "has_box": "是",
                "listed_price": 1_100 + i,
                "sold_price": 1_000 + i,
            }
        )
    for i in range(25):
        rows.append(
            {
                "listing_id": f"B{i:02d}",
                "category": "图书",
                "model": "BOOK-A",
                "condition": "全新",
                "usage_months": 0,
                "has_box": "是",
                "listed_price": 30 + i,
                "sold_price": 10 + i,
            }
        )
    return pd.DataFrame(rows)


def test_normalize_aliases() -> None:
    assert normalize_category("数码产品") == "数码"
    assert normalize_category("家具用品") == "家具"
    assert normalize_condition("9成新") == "九成新"
    assert normalize_condition("8成新") == "八成新"


def test_parse_price() -> None:
    assert parse_price("1,299元") == pytest.approx(1_299.0)
    assert parse_price(300) == pytest.approx(300.0)
    assert math.isnan(parse_price("面议"))


def test_hierarchical_median() -> None:
    baseline = fit_price_baseline(_train_frame())
    row = {
        "category_clean": "数码",
        "model_clean": "K87",
        "condition_clean": "九成新",
    }
    assert baseline.predict_one(row) == pytest.approx(1_012.0)
    fallback = {"category_clean": "图书", "model_clean": "BOOK-A", "condition_clean": "全新"}
    assert baseline.predict_one(fallback) == pytest.approx(22.0)
    unknown = {"category_clean": "家具", "model_clean": "FURN-A", "condition_clean": "全新"}
    assert baseline.predict_one(unknown) == pytest.approx(baseline.global_median)


def test_risk_score_prefers_low_price() -> None:
    low = {
        "listed_price": 50,
        "seller_tenure_days": 20,
        "seller_hist_sales": 0,
        "category": "数码",
        "model": "K87",
        "condition": "九成新",
        "usage_months": 6,
        "has_box": "是",
        "title": "数码 K87 九成新 出",
    }
    high = {
        **low,
        "listed_price": 100,
        "seller_tenure_days": 800,
        "seller_hist_sales": 40,
        "title": "数码 K87 九成新 出",
    }
    assert risk_score_one(low, 100.0) > risk_score_one(high, 100.0)


def test_risk_score_invalid_price_like_missing() -> None:
    base = {
        "listed_price": "面议",
        "seller_tenure_days": 200,
        "seller_hist_sales": 3,
        "category": "数码",
        "model": "K87",
        "condition": "九成新",
        "usage_months": 6,
        "has_box": "是",
        "title": "数码 K87 九成新 出",
    }
    zero = {**base, "listed_price": "0"}
    huge = {**base, "listed_price": 999_999}
    assert risk_score_one(zero, 100.0) == pytest.approx(risk_score_one(base, 100.0))
    assert risk_score_one(huge, 100.0) == pytest.approx(risk_score_one(base, 100.0))


def test_benchmark_latency_keys() -> None:
    baseline = fit_price_baseline(_train_frame())
    info = benchmark_latency(_train_frame(), baseline, n=20)
    assert info["n"] == 20
    assert 0 <= info["p50_ms"] <= info["p95_ms"]
