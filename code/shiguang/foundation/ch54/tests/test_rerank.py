"""Tests for the pairwise feature reranker."""

from __future__ import annotations

import numpy as np

import rerank as rerankmod
from data import Listing
from rerank import FEATURE_NAMES, build_pairs, pair_features, train_logistic


def make_listing(
    listing_id: str,
    family_id: str,
    title: str,
    category: str = "数码",
    condition: str = "九成新",
) -> Listing:
    return Listing(
        listing_id=listing_id,
        family_id=family_id,
        title=title,
        desc="正常使用",
        category=category,
        condition=condition,
        is_accessory=0,
        confusable_with="",
    )


def test_pair_features_shape_and_model_match() -> None:
    query = make_listing("SM1", "F1", "K87 机械键盘 黑色")
    candidate = make_listing("SM2", "F1", "K87 机械键盘 银色")
    features = pair_features(
        query,
        candidate,
        np.array([1.0, 0.0], dtype=np.float32),
        np.array([1.0, 0.0], dtype=np.float32),
        1.0,
    )
    assert features.shape == (len(FEATURE_NAMES),)
    assert features[3] == 1.0
    assert features[4] == 1.0
    assert features[5] == 1.0


def test_logistic_regression_learns_separable_toy() -> None:
    features = np.array([[0.0], [0.1], [0.9], [1.0]])
    labels = np.array([0.0, 0.0, 1.0, 1.0])
    weights = train_logistic(features, labels, l2=0.0, lr=0.5, epochs=500)
    x = np.hstack([np.ones((len(features), 1)), features])
    probabilities = 1.0 / (1.0 + np.exp(-(x @ weights)))
    assert probabilities[0] < 0.5 < probabilities[-1]


def test_build_pairs_uses_train_families_only(monkeypatch) -> None:
    listings = []
    for family in ("T1", "T2"):
        for offset in range(4):
            listings.append(make_listing(f"{family}-{offset}", family, f"K87 键盘 {offset}"))
    for family in ("V1", "X1"):
        for offset in range(4):
            listings.append(make_listing(f"{family}-{offset}", family, f"M20 鼠标 {offset}"))
    train_indices = list(range(8))
    rng = np.random.default_rng(7)
    embeddings = rng.normal(size=(len(listings), 8)).astype(np.float32)
    embeddings /= np.linalg.norm(embeddings, axis=1, keepdims=True)
    seen_families: list[str] = []
    original = rerankmod.pair_features

    def recording_pair_features(query, candidate, query_vector, candidate_vector, bm25_score):
        seen_families.append(candidate.family_id)
        return original(query, candidate, query_vector, candidate_vector, bm25_score)

    monkeypatch.setattr(rerankmod, "pair_features", recording_pair_features)
    features, labels = build_pairs(listings, train_indices, embeddings, seed=11)
    assert isinstance(features, np.ndarray)
    assert features.shape[1] == len(FEATURE_NAMES)
    assert labels.dtype == np.float64
    assert set(labels.tolist()) == {0.0, 1.0}
    assert set(seen_families) <= {"T1", "T2"}
