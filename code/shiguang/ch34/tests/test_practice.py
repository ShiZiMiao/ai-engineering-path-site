"""练习测试：默认 skip；填完 TODO 后去掉对应 skip。"""

from __future__ import annotations

import numpy as np
import pytest

from practice import low_price_flag, mape, recall_at_capacity


@pytest.mark.skip(reason="TODO 1: 填完 practice.mape 后去掉 skip")
def test_mape_practice() -> None:
    assert mape(np.array([100.0, 0.0]), np.array([90.0, 10.0])) == pytest.approx(10.0)


@pytest.mark.skip(reason="TODO 2: 填完 practice.recall_at_capacity 后去掉 skip")
def test_recall_at_capacity_practice() -> None:
    y = np.array([1, 1, 0, 0])
    scores = np.array([0.9, 0.7, 0.6, 0.4])
    assert recall_at_capacity(y, scores, capacity=2) == pytest.approx(1.0)


@pytest.mark.skip(reason="TODO 3: 填完 practice.low_price_flag 后去掉 skip")
def test_low_price_flag_practice() -> None:
    assert low_price_flag(60.0, 100.0) == 1
    assert low_price_flag(80.0, 100.0) == 0
