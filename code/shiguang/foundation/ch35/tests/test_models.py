"""模型工厂：形状、概率范围与 seed 可复现。"""

from __future__ import annotations

import numpy as np

from models import make_price_models, make_risk_models, predict_price, predict_score


def _data():
    rng = np.random.default_rng(42)
    x = rng.normal(size=(80, 5))
    y_price = 10.0 + x[:, 0] * 3.0 + x[:, 1]
    y_risk = (x[:, 0] + x[:, 1] > 0).astype(int)
    if y_risk.sum() in {0, len(y_risk)}:
        y_risk[0] = 1 - y_risk[0]
    return x, y_price, y_risk


def test_price_models_shapes() -> None:
    x, y, _ = _data()
    for model in make_price_models().values():
        model.fit(x, y)
        pred = predict_price(model, x[:10])
        assert pred.shape == (10,)
        assert (pred >= 0).all()
        assert np.isfinite(pred).all()


def test_risk_models_probabilities() -> None:
    x, _, y = _data()
    for model in make_risk_models().values():
        model.fit(x, y)
        scores = predict_score(model, x[:10])
        assert scores.shape == (10,)
        assert ((scores >= 0) & (scores <= 1)).all()


def test_forest_seed_reproducible() -> None:
    x, y, _ = _data()
    a = make_price_models()["forest"]
    b = make_price_models()["forest"]
    a.fit(x, y)
    b.fit(x, y)
    assert np.allclose(a.predict(x), b.predict(x))


def test_hist_seed_reproducible() -> None:
    x, _, y = _data()
    a = make_risk_models()["hist"]
    b = make_risk_models()["hist"]
    a.fit(x, y)
    b.fit(x, y)
    assert np.allclose(predict_score(a, x), predict_score(b, x))
