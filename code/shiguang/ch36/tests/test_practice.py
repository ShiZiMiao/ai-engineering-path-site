"""练习测试：默认逐条 skip；填完一个 TODO，去掉对应 skip 跑一次。"""

from __future__ import annotations

import numpy as np
import pytest

import practice


@pytest.mark.skip(reason="TODO 1: 实现 apply_review_threshold 后去掉 skip")
def test_apply_review_threshold():
    scores = np.array([0.1, 0.5, 0.9])
    assert practice.apply_review_threshold(scores, 0.5).tolist() == [False, True, True]


@pytest.mark.skip(reason="TODO 2: 实现 metric_row 后去掉 skip")
def test_metric_row():
    row = practice.metric_row("HistGBM", 20.0, 25.0)
    assert row["diff"] == -5.0
    assert row["relative"] == -0.2
    assert practice.metric_row("x", 1.0, 0.0)["relative"] != row["relative"]


@pytest.mark.skip(reason="TODO 3: 实现 group_importance 后去掉 skip")
def test_group_importance():
    names = ("model_K87", "model_missing", "condition_ord")
    values = np.array([3.0, -1.0, 2.0])
    groups = practice.group_importance(names, values)
    assert groups["型号"] == 3.0
    assert groups["缺失"] == 0.0
    assert groups["成色"] == 2.0
