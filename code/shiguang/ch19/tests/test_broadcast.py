from __future__ import annotations

import numpy as np
import pytest

from broadcast import normalize_columns, normalize_rows, row_means


def test_row_means_keepdims_shape() -> None:
    matrix = np.array([[1, 2, 3], [4, 5, 6]])
    means = row_means(matrix)
    assert means.shape == (2, 1)
    np.testing.assert_allclose(means, [[2.0], [5.0]])


def test_normalize_rows() -> None:
    matrix = np.array([[1, 2, 3], [4, 5, 6]])
    np.testing.assert_allclose(normalize_rows(matrix), [[-1, 0, 1], [-1, 0, 1]])


def test_normalize_columns_is_a_different_question() -> None:
    matrix = np.array([[1, 2, 3], [4, 5, 6]])
    np.testing.assert_allclose(normalize_columns(matrix), [[-1.5, -1.5, -1.5], [1.5, 1.5, 1.5]])


def test_broadcast_shapes() -> None:
    assert np.broadcast_shapes((4, 1), (1, 6)) == (4, 6)


def test_incompatible_shapes_raise() -> None:
    with pytest.raises(ValueError):
        np.broadcast_shapes((4, 3), (4,))
