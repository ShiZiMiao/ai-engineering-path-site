"""Baselines: analytic random ranking, lexical overlap, untrained encoder."""

from __future__ import annotations

import math

import torch

import encoder as encodermod
import text as textmod
from data import Listing
from evaluate import metrics_from_embeddings


def analytic_random(n_candidates: int = 79, positives: int = 3) -> dict[str, float]:
    """Expected family-hit@1/5 and MRR for a uniformly random ranking."""
    if not 0 < positives < n_candidates:
        raise ValueError("need 0 < positives < n_candidates")
    recall1 = positives / n_candidates
    recall5 = 1.0 - math.comb(n_candidates - positives, 5) / math.comb(n_candidates, 5)
    denominator = math.comb(n_candidates, positives)
    mrr = 0.0
    for rank in range(1, n_candidates - positives + 2):
        probability = math.comb(n_candidates - rank, positives - 1) / denominator
        mrr += probability / rank
    return {"recall@1": recall1, "recall@5": recall5, "mrr": mrr}


def _metrics_from_scores(
    scores: list[list[float]], listings: list[Listing]
) -> dict[str, float | int]:
    n = len(listings)
    hit1 = 0
    hit5 = 0
    reciprocal = 0.0
    for query_index in range(n):
        order = sorted(
            (index for index in range(n) if index != query_index),
            key=lambda index: (-scores[query_index][index], listings[index].listing_id),
        )
        family = listings[query_index].family_id
        relevant = {
            index
            for index, listing in enumerate(listings)
            if index != query_index and listing.family_id == family
        }
        hit1 += int(any(index in relevant for index in order[:1]))
        hit5 += int(any(index in relevant for index in order[:5]))
        first = next((rank for rank, index in enumerate(order, start=1) if index in relevant), 0)
        reciprocal += 1.0 / first if first else 0.0
    return {
        "queries": n,
        "recall@1": hit1 / n,
        "recall@5": hit5 / n,
        "mrr": reciprocal / n,
    }


def lexical_metrics(listings: list[Listing]) -> dict[str, float | int]:
    grams = [textmod.char_ngrams(textmod.listing_text(item.title, item.desc)) for item in listings]
    scores = [[textmod.jaccard(left, right) for right in grams] for left in grams]
    return _metrics_from_scores(scores, listings)


def untrained_metrics(
    listings: list[Listing], vocab: dict[str, int], seed: int = 1704, dim: int = 64
) -> dict[str, float | int]:
    torch.manual_seed(seed)
    model = encodermod.MeanPoolEncoder(len(vocab), dim=dim)
    model.eval()
    texts = [textmod.listing_text(item.title, item.desc) for item in listings]
    embeddings = encodermod.encode_texts(model, texts, vocab)
    return metrics_from_embeddings(embeddings, listings)
