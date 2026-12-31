from __future__ import annotations

import numpy as np

from arrays import describe


def test_describe_2d_array() -> None:
    array = np.arange(6).reshape(2, 3)
    info = describe(array)
    assert info["shape"] == (2, 3)
    assert info["ndim"] == 2
    assert info["size"] == 6
    assert info["dtype"] == "int64"
    assert info["itemsize"] == 8
    assert info["nbytes"] == 48


def test_basic_slice_is_a_view() -> None:
    array = np.arange(5)
    sub = array[1:4]
    sub[0] = 99
    assert array[1] == 99


def test_fancy_index_is_a_copy() -> None:
    array = np.arange(5)
    sub = array[[1, 2, 3]]
    sub[0] = -1
    assert array[1] == 1


def test_axis_reductions_and_keepdims() -> None:
    matrix = np.array([[1, 2, 3], [4, 5, 6]])
    np.testing.assert_array_equal(matrix.sum(axis=0), [5, 7, 9])
    np.testing.assert_array_equal(matrix.sum(axis=1), [6, 15])
    assert matrix.sum(axis=1, keepdims=True).shape == (2, 1)
    assert matrix.sum(axis=0, keepdims=True).shape == (1, 3)
