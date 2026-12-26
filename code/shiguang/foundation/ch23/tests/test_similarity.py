from __future__ import annotations

import numpy as np
import pytest

from features import build_feature_matrix, build_raw_feature_matrix, load_products
from similarity import top_k_similar
from vectors import cosine_matrix


@pytest.fixture(scope="module")
def data():
    rows = load_products()
    features, item_ids, _ = build_feature_matrix(rows)
    raw = build_raw_feature_matrix(rows)
    return rows, features, raw, item_ids


def test_similarity_matrix(data) -> None:
    _, features, _, _ = data
    matrix = cosine_matrix(features)
    assert matrix.shape == (8, 8)
    assert np.allclose(np.diag(matrix), 1.0)
    assert np.allclose(matrix, matrix.T)


def test_scaled_top_neighbors(data) -> None:
    _, features, _, item_ids = data
    query = item_ids.index("SP003")
    top = top_k_similar(features, item_ids, query, k=3)
    assert [item_id for item_id, _ in top[:2]] == ["SP001", "SP008"]
    assert all(item_id != "SP003" for item_id, _ in top)


def test_raw_scores_are_all_near_one(data) -> None:
    _, _, raw, item_ids = data
    query = item_ids.index("SP003")
    top = top_k_similar(raw, item_ids, query, k=3)
    assert all(score > 0.99 for _, score in top)


def test_k_must_be_positive(data) -> None:
    _, features, _, item_ids = data
    with pytest.raises(ValueError):
        top_k_similar(features, item_ids, 0, k=0)
