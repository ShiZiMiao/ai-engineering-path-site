from __future__ import annotations

import numpy as np
import pytest

from vectors import cosine_similarity, dot, l2_norm, normalize_rows


def test_l2_norm() -> None:
    assert l2_norm(np.array([3.0, 4.0])) == pytest.approx(5.0)


def test_dot() -> None:
    assert dot(np.array([1.0, 2.0]), np.array([3.0, 4.0])) == pytest.approx(11.0)


def test_cosine_basic_angles() -> None:
    assert cosine_similarity(np.array([1.0, 0.0]), np.array([1.0, 0.0])) == pytest.approx(1.0)
    assert cosine_similarity(np.array([1.0, 0.0]), np.array([0.0, 1.0])) == pytest.approx(0.0)
    assert cosine_similarity(np.array([1.0, 0.0]), np.array([-1.0, 0.0])) == pytest.approx(-1.0)


def test_cosine_zero_vector() -> None:
    with pytest.raises(ValueError):
        cosine_similarity(np.array([0.0, 0.0]), np.array([1.0, 0.0]))


def test_normalize_rows() -> None:
    unit = normalize_rows(np.array([[3.0, 4.0], [0.0, 2.0]]))
    assert np.allclose(np.linalg.norm(unit, axis=1), 1.0)
