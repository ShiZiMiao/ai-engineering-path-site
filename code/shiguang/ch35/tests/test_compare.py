"""选型规则：主指标、护栏、延迟与回退 baseline。"""

from __future__ import annotations

from compare import select_price_model, select_risk_model


def _rows():
    baseline = {
        "model": "baseline",
        "mae": 25.918,
        "rmse": 37.746,
        "p95": 86.325,
        "p95_ms": 0.006,
        "recall": 0.258,
        "precision": 0.216,
        "fp": 29,
        "ap": 0.206,
    }
    price = {
        **baseline,
        "model": "hist",
        "mae": 20.118,
        "rmse": 30.0,
        "p95": 60.0,
        "p95_ms": 10.0,
    }
    risk = {
        **baseline,
        "model": "logistic",
        "recall": 0.40,
        "precision": 0.25,
        "fp": 20,
        "ap": 0.30,
        "p95_ms": 10.0,
    }
    return baseline, price, risk


def test_select_price_model_picks_passing_candidate() -> None:
    baseline, price, _risk = _rows()
    assert select_price_model([baseline, price]) == "hist"


def test_select_price_model_rejects_guardrail() -> None:
    baseline, price, _risk = _rows()
    price["rmse"] = 40.0  # 比基线 37.746 差
    assert select_price_model([baseline, price]) == "baseline"


def test_select_price_model_rejects_latency() -> None:
    baseline, price, _risk = _rows()
    price["p95_ms"] = 250.0
    assert select_price_model([baseline, price]) == "baseline"


def test_select_risk_model_picks_passing_candidate() -> None:
    baseline, _price, risk = _rows()
    assert select_risk_model([baseline, risk]) == "logistic"


def test_select_risk_model_rejects_precision_guardrail() -> None:
    baseline, _price, risk = _rows()
    risk["precision"] = 0.10  # 比基线 0.216 差
    assert select_risk_model([baseline, risk]) == "baseline"


def test_select_risk_model_rejects_latency() -> None:
    baseline, _price, risk = _rows()
    risk["p95_ms"] = 250.0
    assert select_risk_model([baseline, risk]) == "baseline"
