"""指标：混淆计数、分母为 0、Wilson 区间与分组表。"""

from __future__ import annotations

import math

import pandas as pd
import pytest

from metrics import (
    compute_metrics,
    confusion_counts,
    format_report,
    group_report,
    wilson_ci,
)


def test_confusion_counts() -> None:
    y = [1, 1, 0, 0]
    p = [1, 0, 1, 0]
    assert confusion_counts(y, p) == (1, 1, 1, 1)


def test_compute_metrics_mixed() -> None:
    m = compute_metrics([1, 1, 0, 0], [1, 0, 1, 0])
    assert m["tpr"] == pytest.approx(0.5)
    assert m["fpr"] == pytest.approx(0.5)
    assert m["ppv"] == pytest.approx(0.5)
    assert m["accuracy"] == pytest.approx(0.5)


def test_zero_denominator_is_nan() -> None:
    m = compute_metrics([0, 0], [0, 0])
    assert math.isnan(float(m["tpr"]))
    assert math.isnan(float(m["ppv"]))
    assert m["fpr"] == pytest.approx(0.0)


def test_wilson_ci() -> None:
    lo, hi = wilson_ci(5, 10)
    assert 0.0 <= lo < 0.5 < hi <= 1.0
    nan_lo, nan_hi = wilson_ci(0, 0)
    assert math.isnan(nan_lo) and math.isnan(nan_hi)


def test_group_report_and_format() -> None:
    df = pd.DataFrame(
        {
            "seller_group": ["甲", "甲", "乙", "乙"],
            "needs_review": [1, 0, 0, 0],
        }
    )
    pred = [1, 0, 1, 0]
    report = group_report(df, pred)
    assert report["group"].tolist() == ["甲", "乙"]
    assert report["n"].tolist() == [2, 2]
    assert {"tp", "fp", "tn", "fn"}.issubset(report.columns)
    narrow = format_report(report)
    assert "tpr_95ci" in narrow.columns
    assert "fpr_95ci" in narrow.columns
