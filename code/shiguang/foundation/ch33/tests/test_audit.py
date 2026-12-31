"""审计脚本：数据检查、打分长度、阈值表与代理对照。"""

from __future__ import annotations

import numpy as np

from audit import fit_scores, proxy_compare, threshold_sweep
from checks import check_data
from data import SPLIT_SEED, generate_cases
from split import split_cases


def test_check_data_passes() -> None:
    info = check_data(generate_cases())
    assert info["group_sizes"] == {"甲": 360, "乙": 240}
    assert info["tenure_median_gap"] > 180
    assert info["model_metric_gap"] > 0.05
    assert info["test_n"] == 120


def test_fit_scores_shape() -> None:
    df = generate_cases()
    splits = split_cases(df, SPLIT_SEED)
    _model, scores = fit_scores(splits.train, splits.test)
    assert scores.shape == (len(splits.test),)
    assert np.all((scores >= 0) & (scores <= 1))


def test_threshold_sweep_rows() -> None:
    df = generate_cases()
    splits = split_cases(df, SPLIT_SEED)
    _, scores = fit_scores(splits.train, splits.val)
    table = threshold_sweep(splits.val, scores, thresholds=(0.4, 0.6))
    assert len(table) == 6
    assert set(table["group"]) == {"all", "甲", "乙"}


def test_proxy_compare_versions() -> None:
    df = generate_cases()
    splits = split_cases(df, SPLIT_SEED)
    table = proxy_compare(splits.train, splits.test)
    assert set(table["version"]) == {"without_group", "with_group"}
    assert len(table) == 4
