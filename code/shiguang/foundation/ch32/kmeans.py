"""KMeans：从零实现 + sklearn 对照。

主线只依赖 NumPy；sklearn 只在对照函数里出现。
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class KMeansResult:
    centers: np.ndarray
    labels: np.ndarray
    inertia: float
    n_iter: int
    seed: int


def pairwise_sq_dists(x: np.ndarray, centers: np.ndarray) -> np.ndarray:
    """(n, k) 的平方欧氏距离；600×7 直接广播足够快。"""
    diff = x[:, None, :] - centers[None, :, :]
    return np.einsum("nkd,nkd->nk", diff, diff)


def assign_labels(x: np.ndarray, centers: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """每个点到最近中心；返回 (标签, 到最近中心的平方距离)。"""
    d2 = pairwise_sq_dists(x, centers)
    labels = d2.argmin(axis=1)
    return labels, d2[np.arange(len(x)), labels]


def update_centers(
    x: np.ndarray,
    labels: np.ndarray,
    k: int,
    old_centers: np.ndarray | None = None,
) -> np.ndarray:
    """按簇取均值；空簇保留旧中心（第一轮则用离整体均值最远的点）。"""
    n_features = x.shape[1]
    centers = np.empty((k, n_features), dtype=float)
    fallback = x[np.argmax(((x - x.mean(axis=0)) ** 2).sum(axis=1))]
    for j in range(k):
        mask = labels == j
        if mask.any():
            centers[j] = x[mask].mean(axis=0)
        elif old_centers is not None:
            centers[j] = old_centers[j]
        else:
            centers[j] = fallback
    return centers


def inertia(x: np.ndarray, centers: np.ndarray, labels: np.ndarray) -> float:
    """簇内平方和；KMeans 的目标函数。"""
    diff = x - centers[labels]
    return float(np.einsum("nd,nd->", diff, diff))


def fit_kmeans(
    x: np.ndarray,
    k: int,
    *,
    n_init: int = 10,
    max_iter: int = 300,
    seed: int = 2032,
) -> KMeansResult:
    """随机初始化 + 多轮重启；取 inertia 最小的一轮。"""
    if k < 1:
        raise ValueError("k 必须 >= 1")
    if k > len(x):
        raise ValueError("k 不能大于样本数")

    rng = np.random.default_rng(seed)
    best: KMeansResult | None = None
    for _ in range(n_init):
        idx = rng.choice(len(x), size=k, replace=False)
        centers = x[idx].copy()
        n_iter = 0
        for n_iter in range(1, max_iter + 1):
            labels, _ = assign_labels(x, centers)
            new_centers = update_centers(x, labels, k, old_centers=centers)
            if np.allclose(new_centers, centers, atol=1e-8, rtol=0):
                centers = new_centers
                break
            centers = new_centers
        labels, _ = assign_labels(x, centers)
        result = KMeansResult(
            centers=centers,
            labels=labels,
            inertia=inertia(x, centers, labels),
            n_iter=n_iter,
            seed=seed,
        )
        if best is None or result.inertia < best.inertia:
            best = result

    assert best is not None
    return best


def kmeanspp_init(x: np.ndarray, k: int, rng: np.random.Generator) -> np.ndarray:
    """L3：k-means++ 初始化；按到已选中心的最短距离平方加权抽点。"""
    centers = [x[rng.integers(len(x))]]
    for _ in range(1, k):
        d2 = np.min(
            [((x - c) ** 2).sum(axis=1) for c in centers],
            axis=0,
        )
        total = d2.sum()
        if total == 0:
            centers.append(x[rng.integers(len(x))])
            continue
        probs = d2 / total
        centers.append(x[rng.choice(len(x), p=probs)])
    return np.vstack(centers)


def fit_kmeans_sklearn(x: np.ndarray, k: int, *, seed: int = 2032):
    """工具层对照；显式设置 n_init/random_state，不依赖默认值。"""
    from sklearn.cluster import KMeans

    model = KMeans(n_clusters=k, n_init=10, random_state=seed)
    labels = model.fit_predict(x)
    return model, labels
