"""练习测试：默认逐条 skip；填完一个 TODO，去掉对应 skip。"""

from __future__ import annotations

import numpy as np
import pytest

from practice import (
    assign_labels,
    distance_to_centers,
    inertia,
    kmeanspp_init,
    pca_scores,
    reconstruction_error,
    silhouette_simple,
    update_centers,
    zscore,
)

POINTS = np.array(
    [
        [1.0, 1.0],
        [2.0, 1.0],
        [1.0, 2.0],
        [8.0, 8.0],
        [9.0, 8.0],
        [8.0, 9.0],
    ]
)
CENTERS = np.array([[1.0, 1.0], [9.0, 9.0]])


@pytest.mark.skip(reason="TODO 1")
def test_assign_labels() -> None:
    labels, distances = assign_labels(POINTS, CENTERS)
    assert labels.tolist() == [0, 0, 0, 1, 1, 1]
    assert distances.shape == (6,)


@pytest.mark.skip(reason="TODO 2")
def test_update_centers() -> None:
    labels = np.array([0, 0, 0, 1, 1, 1])
    centers = update_centers(POINTS, labels, k=2)
    assert centers == pytest.approx(np.array([[4 / 3, 4 / 3], [25 / 3, 25 / 3]]))


@pytest.mark.skip(reason="TODO 3")
def test_inertia() -> None:
    labels = np.array([0, 0, 0, 1, 1, 1])
    centers = update_centers(POINTS, labels, k=2)
    assert inertia(POINTS, centers, labels) == pytest.approx(2.6666667)


@pytest.mark.skip(reason="TODO 4")
def test_zscore() -> None:
    x = np.array([[1.0, 10.0], [2.0, 20.0], [3.0, 30.0]])
    z = zscore(x)
    assert np.allclose(z.mean(axis=0), 0.0)
    assert np.allclose(z.std(axis=0, ddof=0), 1.0)


@pytest.mark.skip(reason="TODO 5")
def test_pca_scores() -> None:
    rng = np.random.default_rng(0)
    x = zscore(rng.normal(size=(20, 4)))
    scores, ratio = pca_scores(x, n_components=2)
    assert scores.shape == (20, 2)
    assert ratio.shape == (2,)
    assert ratio[0] >= ratio[1]


@pytest.mark.skip(reason="TODO 6")
def test_distance_to_centers() -> None:
    distances = distance_to_centers(POINTS, CENTERS)
    assert distances.shape == (6,)
    assert distances[1] == pytest.approx(1.0)


@pytest.mark.skip(reason="L3 TODO 7")
def test_silhouette_simple() -> None:
    rng = np.random.default_rng(0)
    x = np.vstack([rng.normal(0, 0.1, (10, 2)), rng.normal(5, 0.1, (10, 2))])
    labels = np.array([0] * 10 + [1] * 10)
    assert silhouette_simple(x, labels) > 0.9


@pytest.mark.skip(reason="L3 TODO 8")
def test_reconstruction_error() -> None:
    rng = np.random.default_rng(0)
    x = zscore(rng.normal(size=(20, 4)))
    err = reconstruction_error(x, n_components=2)
    assert err.shape == (20,)
    assert (err >= 0).all()


@pytest.mark.skip(reason="L3 TODO 9")
def test_kmeanspp_init() -> None:
    centers = kmeanspp_init(POINTS, k=2, seed=2032)
    assert centers.shape == (2, 2)
    assert not np.allclose(centers[0], centers[1])
