"""练习测试：默认 skip；填完 TODO 后去掉对应 skip。"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from practice import mae_by_group, price_gap_ratio, title_length


@pytest.mark.skip(reason="TODO 1: 填完 practice.price_gap_ratio 后去掉 skip")
def test_price_gap_ratio_practice() -> None:
    assert price_gap_ratio(80.0, 100.0) == pytest.approx(0.8)
    assert np.isnan(price_gap_ratio("面议", 100.0))
    assert np.isnan(price_gap_ratio(0, 100.0))


@pytest.mark.skip(reason="TODO 2: 填完 practice.title_length 后去掉 skip")
def test_title_length_practice() -> None:
    assert title_length("abc") == 3
    assert title_length(None) == 0


@pytest.mark.skip(reason="TODO 3: 填完 practice.mae_by_group 后去掉 skip")
def test_mae_by_group_practice() -> None:
    frame = pd.DataFrame({"category": ["数码", "数码", "图书"]})
    y_true = np.array([100.0, 120.0, 80.0])
    pred = np.array([90.0, 110.0, 70.0])
    result = mae_by_group(frame, y_true, pred, "category")
    assert set(result.columns) == {"category", "n", "mae"}
    assert result.loc[result["category"] == "数码", "n"].item() == 2
    assert result.loc[result["category"] == "数码", "mae"].item() == pytest.approx(10.0)
    assert result.loc[result["category"] == "图书", "mae"].item() == pytest.approx(10.0)
