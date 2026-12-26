from __future__ import annotations

import numpy as np
import pytest

from practice import cosine_similarity, l2_norm, normalize_rows, rank_k_reconstruction


@pytest.mark.skip(reason="TODO: 填完 l2_norm 后去掉 skip")
def test_l2_norm() -> None:
    assert l2_norm(np.array([3.0, 4.0])) == pytest.approx(5.0)


@pytest.mark.skip(reason="TODO: 填完 cosine_similarity 后去掉 skip")
def test_cosine_similarity() -> None:
    assert cosine_similarity(np.array([1.0, 0.0]), np.array([1.0, 0.0])) == pytest.approx(1.0)


@pytest.mark.skip(reason="TODO: 填完 normalize_rows 后去掉 skip")
def test_normalize_rows() -> None:
    unit = normalize_rows(np.array([[3.0, 4.0]]))
    assert np.allclose(np.linalg.norm(unit, axis=1), 1.0)


@pytest.mark.skip(reason="TODO: 填完 rank_k_reconstruction 后去掉 skip")
def test_rank_k_reconstruction() -> None:
    matrix = np.array([[1.0, 0.0], [0.0, 1.0], [1.0, 1.0]])
    u, s, vt = np.linalg.svd(matrix, full_matrices=False)
    approximation = rank_k_reconstruction(u, s, vt, k=1)
    assert approximation.shape == matrix.shape
