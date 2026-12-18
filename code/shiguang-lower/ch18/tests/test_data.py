"""Tests for the chapter 17 data adapter and ANN generator."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from data import family_split, make_ann_queries, make_ann_vectors, read_listings, split_indices

CH17 = Path(__file__).resolve().parents[2] / "ch17"


@pytest.mark.skipif(not (CH17 / "data" / "listings.csv").exists(), reason="chapter 17 data missing")
def test_listing_counts_and_split() -> None:
    listings = read_listings(CH17 / "data" / "listings.csv")
    assert len(listings) == 400
    mapping = family_split(listings, seed=1702)
    assert len(set(mapping.values())) == 3
    assert len(split_indices(listings, mapping, "train")) == 240
    assert len(split_indices(listings, mapping, "val")) == 80
    assert len(split_indices(listings, mapping, "test")) == 80


def test_ann_shapes_and_normalization() -> None:
    vectors, labels = make_ann_vectors(count=500, dim=32, clusters=8, seed=1)
    queries = make_ann_queries(count=10, dim=32, clusters=8, seed=2, center_seed=1)
    assert vectors.shape == (500, 32)
    assert labels.shape == (500,)
    assert queries.shape == (10, 32)
    assert np.allclose(np.linalg.norm(vectors, axis=1), 1.0, atol=1e-5)
    assert np.allclose(np.linalg.norm(queries, axis=1), 1.0, atol=1e-5)
