from __future__ import annotations

import numpy as np
import pytest

from features import FEATURE_NAMES, build_feature_matrix, build_raw_feature_matrix, load_products


@pytest.fixture(scope="module")
def data():
    rows = load_products()
    features, item_ids, imputed = build_feature_matrix(rows)
    return rows, features, item_ids, imputed


def test_shape_and_names(data) -> None:
    _, features, item_ids, _ = data
    assert features.shape == (8, 6)
    assert len(item_ids) == 8
    assert len(FEATURE_NAMES) == 6


def test_imputed_price(data) -> None:
    _, features, item_ids, imputed = data
    assert sum(imputed) == 1
    assert item_ids[imputed.index(True)] == "SP007"
    assert features[6, 0] == pytest.approx((120 - 25) / (450 - 25))


def test_ranges_and_one_hot(data) -> None:
    _, features, _, _ = data
    assert not np.isnan(features).any()
    assert np.allclose(features.min(axis=0), 0.0)
    assert np.allclose(features.max(axis=0), 1.0)
    assert np.allclose(features[:, 2:].sum(axis=1), 1.0)


def test_raw_matrix_keeps_price_scale(data) -> None:
    rows, _, _, _ = data
    raw = build_raw_feature_matrix(rows)
    assert raw.shape == (8, 6)
    assert raw[0, 0] == pytest.approx(300.0)
    assert raw[6, 0] == pytest.approx(120.0)
