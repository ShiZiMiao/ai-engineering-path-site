"""广播：按行/按列归一化，以及错误轴和错误形状的对照。"""

from __future__ import annotations

import numpy as np

from data import CATEGORIES, make_category_matrix


def row_means(matrix: np.ndarray) -> np.ndarray:
    """每个品类的均价，保留 (4,1) 形状，方便广播。"""
    return matrix.mean(axis=1, keepdims=True)


def normalize_rows(matrix: np.ndarray) -> np.ndarray:
    """每个品类减去自己的均价：矩阵 (4,6) 减去列向量 (4,1)。"""
    return matrix - row_means(matrix)


def normalize_columns(matrix: np.ndarray) -> np.ndarray:
    """每个商品位置减去该位置的列均价；这是另一个问题。"""
    return matrix - matrix.mean(axis=0, keepdims=True)


def run() -> None:
    """打印行/列归一化的形状和数值，并演示两种形状错误。"""
    matrix = make_category_matrix()
    means = row_means(matrix)
    normalized = normalize_rows(matrix)
    column_means = matrix.mean(axis=0, keepdims=True)

    print("categories =", CATEGORIES)
    print("matrix.shape =", matrix.shape)
    print("row_means.shape =", means.shape)
    print("row_means =", means.round(2).ravel())
    print("normalized.shape =", normalized.shape)
    print("normalized =")
    print(normalized.round(2))
    print("column_means.shape =", column_means.shape)
    print("column_means =", column_means.round(2).ravel())
    print("wrong_axis_first_row =", normalize_columns(matrix)[0].round(2))

    try:
        matrix - matrix.mean(axis=1)
    except ValueError as exc:
        print("mean(axis=1) 直接相减的错误 =", exc)

    print("broadcast_shapes((4,1),(1,6)) =", np.broadcast_shapes((4, 1), (1, 6)))
    print("row_means.nbytes =", means.nbytes)
    print("np.tile(row_means, (1,6)).nbytes =", np.tile(means, (1, 6)).nbytes)


if __name__ == "__main__":
    run()
