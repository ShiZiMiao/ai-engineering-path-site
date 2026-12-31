"""第 23 章：相似度排序与 top-k 邻居。"""

from __future__ import annotations

import numpy as np

from vectors import cosine_matrix


def top_k_similar(
    matrix: np.ndarray,
    item_ids: list[str],
    query_index: int,
    k: int = 3,
) -> list[tuple[str, float]]:
    """返回与 query_index 最相似的 k 个商品；matrix 是特征矩阵，不是相似度矩阵。"""
    if not 0 <= query_index < len(item_ids):
        raise IndexError("query_index out of range")
    if k < 1:
        raise ValueError("k must be >= 1")

    scores = cosine_matrix(matrix)[query_index]
    order = np.argsort(-scores)
    results: list[tuple[str, float]] = []
    for index in order:
        index_int = int(index)
        if index_int == query_index:
            continue
        results.append((item_ids[index_int], float(scores[index_int])))
        if len(results) == k:
            break
    return results
