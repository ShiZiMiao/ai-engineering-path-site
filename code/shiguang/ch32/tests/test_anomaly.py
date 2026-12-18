"""异常：top share、注入检查、复核清单列。"""

from __future__ import annotations

import numpy as np
import pandas as pd

from anomaly import (
    evaluate_injected,
    flag_top_share,
    reconstruction_flags,
)
from data import FEATURE_COLUMNS, generate_users


def test_flag_count() -> None:
    scores = np.arange(600, dtype=float)
    flags = flag_top_share(scores, share=0.02)
    assert flags.sum() == 12
    assert flags[-1]
    assert not flags[0]


def test_injected_check() -> None:
    truth = pd.DataFrame(
        {
            "is_injected_outlier": [True, True, False, False, False, False],
        }
    )
    flags = np.array([True, False, True, False, False, False])
    check = evaluate_injected(flags, truth)
    assert check.tp == 1
    assert check.fp == 1
    assert check.fn == 1
    assert check.precision == 0.5
    assert check.recall == 0.5


def test_review_table_columns() -> None:
    df, _truth = generate_users()
    scores = np.linspace(0, 1, len(df))
    flags = flag_top_share(scores, share=0.02)
    from anomaly import review_table

    table = review_table(df, scores, flags, top=5)
    assert list(table.columns) == ["user_id", "distance", "flagged", *FEATURE_COLUMNS]
    assert len(table) == 5


def test_reconstruction_flags() -> None:
    df, _truth = generate_users()
    from features import scaled_matrix

    x, _scaler = scaled_matrix(df)
    flags, scores = reconstruction_flags(x, n_components=2, share=0.02)
    assert flags.sum() == 12
    assert scores.shape == (len(df),)
    assert (scores >= 0).all()
