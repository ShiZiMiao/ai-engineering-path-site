from __future__ import annotations

import numpy as np
import pytest

from features import build_feature_matrix, load_products
from svd_demo import (
    energy_share,
    project_2d,
    rank_k_reconstruction,
    relative_reconstruction_error,
    svd_components,
)

SMALL = np.array([[1.0, 0.0], [0.0, 1.0], [1.0, 1.0]])


def test_small_matrix_singular_values() -> None:
    _, singular_values, _ = svd_components(SMALL)
    assert np.allclose(singular_values, [np.sqrt(3.0), 1.0])


def test_small_matrix_rank_one() -> None:
    u, singular_values, vt = svd_components(SMALL)
    approximation = rank_k_reconstruction(u, singular_values, vt, k=1)
    expected = np.array([[0.5, 0.5], [0.5, 0.5], [1.0, 1.0]])
    assert np.allclose(approximation, expected)
    assert energy_share(singular_values)[0] == pytest.approx(0.75)
    assert relative_reconstruction_error(SMALL, approximation) == pytest.approx(0.5)


def test_product_matrix_svd() -> None:
    features, _, _ = build_feature_matrix(load_products())
    u, singular_values, vt = svd_components(features)
    assert len(singular_values) == 6
    approximation = rank_k_reconstruction(u, singular_values, vt, k=6)
    assert relative_reconstruction_error(features, approximation) == pytest.approx(0.0, abs=1e-10)
    assert project_2d(features, vt).shape == (8, 2)


def test_k_out_of_range() -> None:
    u, singular_values, vt = svd_components(SMALL)
    with pytest.raises(ValueError):
        rank_k_reconstruction(u, singular_values, vt, k=0)
