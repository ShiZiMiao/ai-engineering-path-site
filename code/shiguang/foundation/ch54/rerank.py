"""Pairwise feature reranker for the chapter 18 lab.

This is deliberately not a cross-encoder: features are hand-written and the
scorer is logistic regression.  It keeps the two-stage contract (score every
candidate pair, cannot precompute a single document vector) without pulling in
a Transformer.
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass

import numpy as np

from bm25 import BM25Index
from data import Listing
from embed import listing_text, normalize
from hybrid import bm25_rankings, dense_rankings, fuse_rankings
from metrics import evaluate_rankings, percentile

FEATURE_NAMES = (
    "dense_cosine",
    "bm25",
    "char_bigram_jaccard",
    "model_token_match",
    "category_match",
    "condition_match",
    "length_ratio",
)


def char_bigrams(text: str) -> set[str]:
    text = normalize(text)
    if len(text) < 2:
        return {text} if text else set()
    return {text[index : index + 2] for index in range(len(text) - 1)}


def jaccard(left: set[str], right: set[str]) -> float:
    if not left or not right:
        return 0.0
    union = left | right
    return len(left & right) / len(union) if union else 0.0


def model_tokens(text: str) -> set[str]:
    import re

    return set(re.findall(r"[a-z]+\d+", normalize(text)))


def pair_features(
    query: Listing,
    candidate: Listing,
    query_vector: np.ndarray,
    candidate_vector: np.ndarray,
    bm25_score: float,
) -> np.ndarray:
    query_text = listing_text(query.title, query.desc)
    candidate_text = listing_text(candidate.title, candidate.desc)
    model_match = 1.0 if model_tokens(query_text) & model_tokens(candidate_text) else 0.0
    short = min(len(normalize(query_text)), len(normalize(candidate_text)))
    long = max(len(normalize(query_text)), len(normalize(candidate_text)))
    length_ratio = short / long if long else 0.0
    return np.array(
        [
            float(np.dot(query_vector, candidate_vector)),
            float(bm25_score),
            jaccard(char_bigrams(query_text), char_bigrams(candidate_text)),
            model_match,
            1.0 if query.category == candidate.category else 0.0,
            1.0 if query.condition == candidate.condition else 0.0,
            length_ratio,
        ],
        dtype=np.float64,
    )


@dataclass
class Standardizer:
    mean: np.ndarray
    std: np.ndarray

    @classmethod
    def fit(cls, features: np.ndarray) -> Standardizer:
        mean = features.mean(axis=0)
        std = features.std(axis=0)
        std[std == 0.0] = 1.0
        return cls(mean=mean, std=std)

    def transform(self, features: np.ndarray) -> np.ndarray:
        return (features - self.mean) / self.std


def train_bm25_index(
    listings: list[Listing],
    train_indices: list[int],
    bm25_k1: float = 1.5,
    bm25_b: float = 0.75,
) -> BM25Index:
    """Build the one BM25 feature extractor used by train, val, and test."""
    train_corpus = sorted(set(train_indices))
    train_docs = [
        listing_text(listings[index].title, listings[index].desc) for index in train_corpus
    ]
    return BM25Index(train_docs, k1=bm25_k1, b=bm25_b)


def build_pairs(
    listings: list[Listing],
    train_indices: list[int],
    embeddings: np.ndarray,
    seed: int = 1803,
    negatives_per_query: int = 4,
    bm25_k1: float = 1.5,
    bm25_b: float = 0.75,
    bm25_index: BM25Index | None = None,
) -> tuple[np.ndarray, np.ndarray]:
    """Build (features, labels) from train families only.

    Positives are same-family listings.  Negatives are drawn only from the
    train corpus: two hard negatives from the same category, then random
    other-family listings.  The BM25 feature extractor is fit on the train
    corpus and is also used on validation/test candidates via
    ``BM25Index.score_text``, so the feature scale does not change across
    splits.
    """
    train_corpus = sorted(set(train_indices))
    train_bm25 = bm25_index or train_bm25_index(listings, train_indices, bm25_k1, bm25_b)
    local = {global_index: position for position, global_index in enumerate(train_corpus)}
    rng = np.random.default_rng(seed)
    by_family: dict[str, list[int]] = {}
    for index in train_indices:
        item = listings[index]
        by_family.setdefault(item.family_id, []).append(index)
    features: list[np.ndarray] = []
    labels: list[float] = []
    for query_index in train_indices:
        query = listings[query_index]
        query_text = listing_text(query.title, query.desc)
        positives = [index for index in by_family[query.family_id] if index != query_index]
        for candidate_index in positives:
            candidate = listings[candidate_index]
            features.append(
                pair_features(
                    query,
                    candidate,
                    embeddings[query_index],
                    embeddings[candidate_index],
                    train_bm25.score_text(
                        query_text, listing_text(candidate.title, candidate.desc)
                    ),
                )
            )
            labels.append(1.0)
        bm25_scores = np.asarray(train_bm25.scores(query_text), dtype=np.float64)
        bm25_scores[local[query_index]] = -math.inf
        ranking = np.argsort(-bm25_scores).tolist()
        same_category = [
            train_corpus[position]
            for position in ranking
            if listings[train_corpus[position]].family_id != query.family_id
            and listings[train_corpus[position]].category == query.category
        ]
        hard = same_category[:30]
        random_pool = [
            index for index in train_corpus if listings[index].family_id != query.family_id
        ]
        chosen: list[int] = []
        if hard:
            chosen.extend(rng.choice(hard, size=min(2, len(hard)), replace=False).tolist())
        remaining = [index for index in random_pool if index not in chosen]
        if remaining:
            chosen.extend(
                rng.choice(
                    remaining,
                    size=min(negatives_per_query - len(chosen), len(remaining)),
                    replace=False,
                ).tolist()
            )
        for candidate_index in chosen:
            candidate = listings[candidate_index]
            features.append(
                pair_features(
                    query,
                    candidate,
                    embeddings[query_index],
                    embeddings[candidate_index],
                    train_bm25.score_text(
                        query_text, listing_text(candidate.title, candidate.desc)
                    ),
                )
            )
            labels.append(0.0)
    return np.vstack(features), np.asarray(labels, dtype=np.float64)


def train_logistic(
    features: np.ndarray,
    labels: np.ndarray,
    l2: float = 1e-3,
    lr: float = 0.1,
    epochs: int = 300,
) -> np.ndarray:
    """Full-batch logistic regression with an unpenalized bias."""
    x = np.hstack([np.ones((features.shape[0], 1)), features])
    weights = np.zeros(x.shape[1], dtype=np.float64)
    for _ in range(epochs):
        logits = np.clip(x @ weights, -30.0, 30.0)
        probabilities = 1.0 / (1.0 + np.exp(-logits))
        gradient = x.T @ (probabilities - labels) / len(labels)
        regularization = l2 * weights
        regularization[0] = 0.0
        weights -= lr * (gradient + regularization)
    return weights


def rerank_one(
    query_index: int,
    candidates: list[int],
    listings: list[Listing],
    embeddings: np.ndarray,
    bm25_index: BM25Index,
    standardizer: Standardizer,
    weights: np.ndarray,
    feature_ids: tuple[int, ...] | None = None,
) -> list[int]:
    query = listings[query_index]
    query_text = listing_text(query.title, query.desc)
    rows = []
    for candidate_index in candidates:
        candidate = listings[candidate_index]
        features = pair_features(
            query,
            candidate,
            embeddings[query_index],
            embeddings[candidate_index],
            bm25_index.score_text(query_text, listing_text(candidate.title, candidate.desc)),
        )
        if feature_ids is not None:
            features = features[list(feature_ids)]
        rows.append(standardizer.transform(features))
    if not rows:
        return []
    matrix = np.vstack(rows)
    x = np.hstack([np.ones((matrix.shape[0], 1)), matrix])
    scores = 1.0 / (1.0 + np.exp(-np.clip(x @ weights, -30.0, 30.0)))
    order = np.argsort(-scores)
    return [candidates[int(index)] for index in order]


def rerank_many(
    rankings: list[list[int]],
    listings: list[Listing],
    embeddings: np.ndarray,
    bm25_index: BM25Index,
    standardizer: Standardizer,
    weights: np.ndarray,
    query_indices: list[int],
    feature_ids: tuple[int, ...] | None = None,
) -> list[list[int]]:
    return [
        rerank_one(
            query_index,
            candidates,
            listings,
            embeddings,
            bm25_index,
            standardizer,
            weights,
            feature_ids=feature_ids,
        )
        for query_index, candidates in zip(query_indices, rankings, strict=True)
    ]


def candidate_lists(
    listings: list[Listing],
    embeddings: np.ndarray,
    query_indices: list[int],
    rrf_k: int,
    top_k: int = 50,
    bm25_k1: float = 1.5,
    bm25_b: float = 0.75,
) -> list[list[int]]:
    docs = [listing_text(item.title, item.desc) for item in listings]
    bm25_index = BM25Index(docs, k1=bm25_k1, b=bm25_b)
    sparse = bm25_rankings(bm25_index, listings, query_indices, top_k=top_k)
    dense = dense_rankings(embeddings, listings, query_indices, top_k=top_k)
    return fuse_rankings(sparse, dense, k=rrf_k, top_k=top_k)


def train_and_tune(
    listings: list[Listing],
    embeddings: np.ndarray,
    train_indices: list[int],
    val_indices: list[int],
    val_candidates: list[list[int]],
    seed: int = 1803,
    l2_values: tuple[float, ...] = (0.0, 1e-3, 1e-2),
    epochs: int = 300,
    lr: float = 0.1,
    feature_ids: tuple[int, ...] | None = None,
    bm25_k1: float = 1.5,
    bm25_b: float = 0.75,
) -> tuple[Standardizer, np.ndarray, float, dict[float, float], np.ndarray]:
    train_bm25 = train_bm25_index(listings, train_indices, bm25_k1, bm25_b)
    features, labels = build_pairs(
        listings,
        train_indices,
        embeddings,
        seed=seed,
        bm25_k1=bm25_k1,
        bm25_b=bm25_b,
        bm25_index=train_bm25,
    )
    if feature_ids is not None:
        features = features[:, list(feature_ids)]
    standardizer = Standardizer.fit(features)
    standardized = standardizer.transform(features)
    score_by_l2: dict[float, float] = {}
    best: tuple[float, Standardizer, np.ndarray] | None = None
    for l2 in l2_values:
        weights = train_logistic(standardized, labels, l2=l2, lr=lr, epochs=epochs)
        val_rankings = rerank_many(
            val_candidates,
            listings,
            embeddings,
            train_bm25,
            standardizer,
            weights,
            val_indices,
            feature_ids=feature_ids,
        )
        mrr = float(evaluate_rankings(val_rankings, listings, val_indices)["mrr"])
        score_by_l2[l2] = mrr
        if best is None or mrr > best[0]:
            best = (mrr, standardizer, weights)
    assert best is not None
    return best[1], best[2], best[0], score_by_l2, features


def evaluate(
    listings: list[Listing],
    embeddings: np.ndarray,
    test_indices: list[int],
    candidates: list[list[int]],
    standardizer: Standardizer,
    weights: np.ndarray,
    feature_ids: tuple[int, ...] | None = None,
    bm25_k1: float = 1.5,
    bm25_b: float = 0.75,
    train_indices: list[int] | None = None,
) -> tuple[list[list[int]], dict[str, float | int]]:
    if train_indices is None:
        raise ValueError("train_indices is required for the BM25 feature scale")
    bm25_index = train_bm25_index(listings, train_indices, bm25_k1, bm25_b)
    reranked = rerank_many(
        candidates,
        listings,
        embeddings,
        bm25_index,
        standardizer,
        weights,
        test_indices,
        feature_ids=feature_ids,
    )
    return reranked, evaluate_rankings(reranked, listings, test_indices)


def oracle_recall(
    candidates: list[list[int]], listings: list[Listing], query_indices: list[int], k: int
) -> float:
    values = []
    for order, query_index in zip(candidates, query_indices, strict=True):
        family = listings[query_index].family_id
        values.append(
            float(
                any(
                    listings[index].family_id == family
                    for index in order[:k]
                    if index != query_index
                )
            )
        )
    return float(np.mean(values)) if values else 0.0


def latency_ms(
    listings: list[Listing],
    embeddings: np.ndarray,
    test_indices: list[int],
    candidates: list[list[int]],
    bm25_k1: float = 1.5,
    bm25_b: float = 0.75,
    train_indices: list[int] | None = None,
) -> dict[str, float]:
    if train_indices is None:
        raise ValueError("train_indices is required for the BM25 feature scale")
    bm25_index = train_bm25_index(listings, train_indices, bm25_k1, bm25_b)
    # A trained scorer is not needed for timing; use the first candidate order.
    standardizer = Standardizer(mean=np.zeros(len(FEATURE_NAMES)), std=np.ones(len(FEATURE_NAMES)))
    weights = np.zeros(len(FEATURE_NAMES) + 1)
    for query_index, order in zip(test_indices[:3], candidates[:3], strict=True):
        rerank_one(query_index, order, listings, embeddings, bm25_index, standardizer, weights)
    times = []
    for query_index, order in zip(test_indices, candidates, strict=True):
        started = time.perf_counter()
        rerank_one(query_index, order, listings, embeddings, bm25_index, standardizer, weights)
        times.append((time.perf_counter() - started) * 1000.0)
    return {"median_ms": percentile(times, 50), "p95_ms": percentile(times, 95)}
