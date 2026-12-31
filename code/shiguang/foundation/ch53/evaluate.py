"""Retrieval metrics and error export for the chapter 17 labs."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable, Iterable

import torch

import encoder as encodermod
import text as textmod
from data import Listing


def metrics_for_queries(
    embeddings: torch.Tensor,
    listings: list[Listing],
    query_indices: Iterable[int],
) -> dict[str, float | int]:
    """Family-hit Recall@1/5 and MRR against the full candidate pool.

    Queries with no same-family candidate are skipped and counted in
    ``no_positive_queries``; they cannot contribute a meaningful hit rate.
    """
    if embeddings.shape[0] != len(listings):
        raise ValueError("embeddings and listings must have the same length")
    scores = embeddings @ embeddings.T
    hit1 = 0
    hit5 = 0
    reciprocal = 0.0
    evaluated = 0
    no_positive = 0
    for query_index in query_indices:
        row = scores[query_index].clone()
        row[query_index] = -1e9
        order = torch.argsort(row, descending=True).tolist()
        family = listings[query_index].family_id
        relevant = {
            index
            for index, listing in enumerate(listings)
            if index != query_index and listing.family_id == family
        }
        if not relevant:
            no_positive += 1
            continue
        evaluated += 1
        hit1 += int(any(index in relevant for index in order[:1]))
        hit5 += int(any(index in relevant for index in order[:5]))
        first = next((rank for rank, index in enumerate(order, start=1) if index in relevant), 0)
        reciprocal += 1.0 / first if first else 0.0
    denominator = max(evaluated, 1)
    return {
        "queries": evaluated,
        "no_positive_queries": no_positive,
        "candidate_pool": len(listings),
        "recall@1": hit1 / denominator,
        "recall@5": hit5 / denominator,
        "mrr": reciprocal / denominator,
    }


def metrics_from_embeddings(
    embeddings: torch.Tensor, listings: list[Listing]
) -> dict[str, float | int]:
    return metrics_for_queries(embeddings, listings, range(len(listings)))


def evaluate_model(
    model: encodermod.MeanPoolEncoder,
    listings: list[Listing],
    vocab: dict[str, int],
    max_len: int = 64,
) -> dict[str, float | int]:
    model.eval()
    texts = [textmod.listing_text(item.title, item.desc) for item in listings]
    embeddings = encodermod.encode_texts(model, texts, vocab, max_len=max_len)
    return metrics_from_embeddings(embeddings, listings)


def group_metrics(
    embeddings: torch.Tensor,
    listings: list[Listing],
    key: Callable[[Listing], str],
) -> dict[str, dict[str, float | int]]:
    """Group query metrics while keeping the full candidate pool fixed."""
    groups: dict[str, list[int]] = defaultdict(list)
    for index, listing in enumerate(listings):
        groups[key(listing)].append(index)
    result: dict[str, dict[str, float | int]] = {}
    for name, indices in sorted(groups.items()):
        result[name] = metrics_for_queries(embeddings, listings, indices)
    return result


def error_rows(
    model: encodermod.MeanPoolEncoder,
    listings: list[Listing],
    vocab: dict[str, int],
    max_len: int = 64,
    limit: int = 0,
) -> list[dict[str, object]]:
    """Top-1 errors with both the wrong score and the best correct-family score."""
    model.eval()
    texts = [textmod.listing_text(item.title, item.desc) for item in listings]
    embeddings = encodermod.encode_texts(model, texts, vocab, max_len=max_len)
    scores = embeddings @ embeddings.T
    rows: list[dict[str, object]] = []
    for query_index, query in enumerate(listings):
        row = scores[query_index].clone()
        row[query_index] = -1e9
        order = torch.argsort(row, descending=True).tolist()
        top_index = order[0]
        top = listings[top_index]
        if top.family_id == query.family_id:
            continue
        relevant = [
            index
            for index, listing in enumerate(listings)
            if index != query_index and listing.family_id == query.family_id
        ]
        if not relevant:
            continue
        correct_best_index = max(relevant, key=lambda index: float(scores[query_index, index]))
        correct_rank = next(
            (rank for rank, index in enumerate(order, start=1) if index in relevant), 0
        )
        rows.append(
            {
                "query_id": query.listing_id,
                "query_family": query.family_id,
                "query_category": query.category,
                "query_title": query.title,
                "top1_id": top.listing_id,
                "top1_family": top.family_id,
                "top1_category": top.category,
                "top1_title": top.title,
                "top1_score": round(float(row[top_index].item()), 4),
                "correct_best_id": listings[correct_best_index].listing_id,
                "correct_best_title": listings[correct_best_index].title,
                "correct_best_score": round(
                    float(scores[query_index, correct_best_index].item()), 4
                ),
                "correct_rank": correct_rank,
                "query_is_accessory": query.is_accessory,
                "top1_is_accessory": top.is_accessory,
            }
        )
        if limit > 0 and len(rows) >= limit:
            break
    return rows


def format_metrics(metrics: dict[str, float | int]) -> str:
    return (
        f"queries={metrics['queries']} "
        f"no_positive={metrics['no_positive_queries']} "
        f"pool={metrics['candidate_pool']} "
        f"recall@1={metrics['recall@1']:.4f} "
        f"recall@5={metrics['recall@5']:.4f} "
        f"mrr={metrics['mrr']:.4f}"
    )
