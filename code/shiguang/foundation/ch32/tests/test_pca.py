"""PCA：形状、解释方差、正交性与重构。"""

from __future__ import annotations

import numpy as np

from data import generate_users
from features import scaled_matrix
from pca import pca_sklearn, pca_via_svd, reconstruction_error


def test_pca_shapes_and_ratio() -> None:
    df, _truth = generate_users()
    x, _scaler = scaled_matrix(df)
    result = pca_via_svd(x, n_components=2)
    assert result.scores.shape == (len(df), 2)
    assert result.loadings.shape == (2, 7)
    assert result.explained_variance_ratio.sum() <= 1.0 + 1e-12
    assert result.explained_variance_ratio[0] >= result.explained_variance_ratio[1]


def test_loadings_orthonormal() -> None:
    df, _truth = generate_users()
    x, _scaler = scaled_matrix(df)
    result = pca_via_svd(x, n_components=3)
    gram = result.loadings @ result.loadings.T
    assert np.allclose(gram, np.eye(3), atol=1e-10)


def test_sklearn_matches_ratio() -> None:
    df, _truth = generate_users()
    x, _scaler = scaled_matrix(df)
    ours = pca_via_svd(x, n_components=2)
    model, _scores = pca_sklearn(x, n_components=2)
    assert np.allclose(ours.explained_variance_ratio, model.explained_variance_ratio_, atol=1e-10)
    assert np.allclose(np.abs(ours.loadings), np.abs(model.components_), atol=1e-10)


def test_full_reconstruction_is_zero() -> None:
    df, _truth = generate_users()
    x, _scaler = scaled_matrix(df)
    err = reconstruction_error(x, n_components=7)
    assert np.allclose(err, 0.0, atol=1e-12)


def test_partial_reconstruction_positive() -> None:
    df, _truth = generate_users()
    x, _scaler = scaled_matrix(df)
    err = reconstruction_error(x, n_components=2)
    assert err.shape == (len(df),)
    assert (err >= 0).all()
    assert err.mean() > 0
