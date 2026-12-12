"""KMeans：手算小表、收敛与不变量。"""

from __future__ import annotations

import numpy as np
import pytest

from data import demo_kmeans
from kmeans import (
    assign_labels,
    fit_kmeans,
    inertia,
    update_centers,
)


def test_demo_one_step() -> None:
    demo = demo_kmeans()
    labels, _ = assign_labels(demo.points, demo.centers_init)
    assert labels.tolist() == [0, 0, 0, 1, 1, 1]
    centers = update_centers(demo.points, labels, k=2)
    assert centers[0] == pytest.approx([4 / 3, 4 / 3])
    assert centers[1] == pytest.approx([25 / 3, 25 / 3])
    assert inertia(demo.points, centers, labels) == pytest.approx(2.6666667)


def test_fit_two_blobs() -> None:
    rng = np.random.default_rng(0)
    left = rng.normal(0, 0.3, size=(30, 2))
    right = rng.normal(8, 0.3, size=(30, 2))
    x = np.vstack([left, right])
    result = fit_kmeans(x, k=2, seed=2032)
    assert len(result.labels) == 60
    assert result.inertia > 0
    # 两个团块的标签应各自一致（允许标签编号互换）。
    assert len(set(result.labels[:30])) == 1
    assert len(set(result.labels[30:])) == 1
    assert result.labels[0] != result.labels[-1]


def test_k1_inertia_equals_total_variance() -> None:
    rng = np.random.default_rng(1)
    x = rng.normal(size=(20, 3))
    result = fit_kmeans(x, k=1, seed=2032)
    centered = x - x.mean(axis=0)
    expected = float((centered**2).sum())
    assert result.inertia == pytest.approx(expected)


def test_empty_cluster_guard() -> None:
    x = np.array([[0.0], [0.1], [0.2]])
    labels = np.array([0, 0, 0])
    centers = update_centers(x, labels, k=2)
    assert centers.shape == (2, 1)
    assert np.isfinite(centers).all()
