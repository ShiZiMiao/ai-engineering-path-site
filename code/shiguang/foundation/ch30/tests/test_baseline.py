from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
from baseline import price_baseline, rule_score, threshold_by_f1


def test_rule_score_known() -> None:
    df = pd.DataFrame(
        {
            "usage_months": [10.0],
            "has_box": ["是"],
            "condition": ["八成新"],
            "listed_price": [200],
        }
    )
    assert rule_score(df)[0] == pytest.approx(0.4 * 10 - 8.0)
    assert price_baseline(df)[0] == pytest.approx(170.0)


def test_threshold_by_f1_picks_separating_threshold() -> None:
    y = np.array([0, 0, 1, 1])
    score = np.array([0.1, 0.2, 0.8, 0.9])
    threshold, metrics = threshold_by_f1(y, score)
    assert threshold == pytest.approx(0.8)
    assert metrics["f1"] == pytest.approx(1.0)
