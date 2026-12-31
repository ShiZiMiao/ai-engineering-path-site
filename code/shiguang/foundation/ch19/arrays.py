"""ndarray 的创建、属性、索引、切片与轴。"""

from __future__ import annotations

import numpy as np

from data import load_product_prices, make_category_matrix


def describe(array: np.ndarray) -> dict[str, object]:
    """返回 ndarray 的常用属性，方便打印和测试。"""
    return {
        "shape": array.shape,
        "ndim": array.ndim,
        "size": array.size,
        "dtype": str(array.dtype),
        "itemsize": array.itemsize,
        "nbytes": array.nbytes,
    }


def run() -> None:
    """打印本章用到的数组形状、索引和轴示例。"""
    prices = np.array(load_product_prices(), dtype=np.int64)
    matrix = make_category_matrix()

    print("prices =", prices)
    print("prices.describe =", describe(prices))
    print("prices[0] =", prices[0])
    print("prices[-1] =", prices[-1])
    print("prices[1:4] =", prices[1:4])
    print("prices[prices > 100] =", prices[prices > 100])

    print("matrix.shape =", matrix.shape)
    print("matrix.dtype =", matrix.dtype)
    print("matrix[0, 0] =", matrix[0, 0])
    print("matrix[1, :3] =", matrix[1, :3])
    print("matrix[:, 0] =", matrix[:, 0])
    print("matrix.sum(axis=0) =", matrix.sum(axis=0))
    print("matrix.sum(axis=1) =", matrix.sum(axis=1))
    print("matrix.mean(axis=1) =", matrix.mean(axis=1).round(2))
    print("matrix.mean(axis=1, keepdims=True).shape =", matrix.mean(axis=1, keepdims=True).shape)
    print("matrix.reshape(6, 4).shape =", matrix.reshape(6, 4).shape)
    print("matrix.T.shape =", matrix.T.shape)

    print("np.array([1, 2.5]).dtype =", np.array([1, 2.5]).dtype)
    small = np.array([1, 2, 3], dtype=np.int8)
    print("small.dtype/itemsize/nbytes =", small.dtype, small.itemsize, small.nbytes)


if __name__ == "__main__":
    run()
