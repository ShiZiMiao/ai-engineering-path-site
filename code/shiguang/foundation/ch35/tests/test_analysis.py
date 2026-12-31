"""误差分析：切片、badcase、价格段与配对 bootstrap。"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from analysis import (
    paired_bootstrap_mae_diff,
    price_badcases,
    price_band_summary,
    price_frame,
    risk_badcases,
    risk_frame,
    seller_scope,
    slice_price,
    slice_risk,
)


def _raw_frame() -> pd.DataFrame:
    rows = []
    for i in range(8):
        rows.append(
            {
                "listing_id": f"L{i:02d}",
                "seller_id": "S01" if i < 4 else "S02",
                "category": "数码" if i < 4 else "图书",
                "model": "K87" if i < 4 else "BOOK-A",
                "condition": "九成新",
                "usage_months": 6 + i,
                "has_box": "是",
                "listed_price": 200 + i * 10,
                "sold_price": 100 + i * 20,
                "title": "数码 K87 九成新 出",
                "seller_tenure_days": 100 + i * 50,
                "seller_hist_sales": i,
                "risk_label": 1 if i in {1, 5} else 0,
            }
        )
    return pd.DataFrame(rows)


def test_price_frame_and_slices() -> None:
    frame = _raw_frame()
    pred = frame["sold_price"].to_numpy(dtype=float) + np.array([-5, 5, -5, 5, 0, 0, 0, 0])
    out = price_frame(frame, pred)
    assert "abs_err" in out.columns
    by_category = slice_price(out, "category_clean")
    assert by_category["n"].sum() == len(frame)
    assert set(by_category["category_clean"]) == {"数码", "图书"}
    bad = price_badcases(out, n=3)
    assert len(bad) == 3
    assert bad["abs_err"].is_monotonic_decreasing


def test_risk_frame_and_badcases() -> None:
    frame = _raw_frame()
    scores = np.array([0.1, 0.9, 0.2, 0.8, 0.7, 0.6, 0.3, 0.4])
    out = risk_frame(frame, scores, capacity_frac=0.25)
    assert int(out["selected"].sum()) == 2
    by_category = slice_risk(out, "category_clean")
    assert by_category["n"].sum() == len(frame)
    false_negative, false_positive = risk_badcases(out, n=2)
    assert len(false_negative) <= 2
    assert len(false_positive) <= 2


def test_price_band_summary() -> None:
    frame = _raw_frame()
    baseline = frame["sold_price"].to_numpy(dtype=float) + 10.0
    model = frame["sold_price"].to_numpy(dtype=float) + 2.0
    summary = price_band_summary(frame, baseline, model)
    assert summary["n"].sum() == len(frame)
    assert (summary["model_mae"] <= summary["baseline_mae"]).all()


def test_seller_scope() -> None:
    frame = _raw_frame()
    scope = seller_scope(frame, {"S01"})
    assert scope.tolist() == ["seen"] * 4 + ["unseen"] * 4


def test_paired_bootstrap() -> None:
    y = np.array([100.0, 200.0, 300.0, 400.0])
    a = y + 10.0
    b = y + 2.0
    result = paired_bootstrap_mae_diff(y, a, b, n_boot=200, seed=1)
    assert result.mean_diff == pytest.approx(8.0)
    assert result.low <= result.mean_diff <= result.high
    assert result.n_boot == 200
