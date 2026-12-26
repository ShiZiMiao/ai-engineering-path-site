"""Compare family-level and item-level training on the same test pool.

The old leak.csv compared two different test sets: the item-level test had
many queries without any same-family candidate.  This version trains both
models on their own splits, then evaluates both on the *same* family-level
test pool (80 queries, 79 candidates, 3 positives), and reports a seen-family
subset as well.  Only the seen-family subset can carry a leakage signal.
"""

from __future__ import annotations

import data as datamod
import encoder as encodermod
import evaluate as evalm
import text as textmod
import train as trainmod


def _embeddings(model, vocab: dict[str, int], listings, max_len: int):
    texts = [textmod.listing_text(item.title, item.desc) for item in listings]
    return encodermod.encode_texts(model, texts, vocab, max_len=max_len)


def run_leak(
    config: trainmod.TrainConfig | None = None, epochs: int | None = None
) -> dict[str, dict[str, float | int] | int]:
    config = config or trainmod.TrainConfig()
    epochs = config.smoke_epochs if epochs is None else epochs
    listings, families = datamod.make_dataset(seed=config.gen_seed)
    family_mapping = datamod.family_split(families, seed=config.split_seed)
    test = datamod.family_select(listings, family_mapping, "test")
    item_mapping = datamod.item_split(listings, seed=config.split_seed)
    item_train = datamod.select_split(listings, item_mapping, "train")
    seen_families = {listing.family_id for listing in item_train}
    seen_indices = [
        index for index, listing in enumerate(test) if listing.family_id in seen_families
    ]

    family_result = trainmod.train_model(
        "family", epochs=epochs, config=config, verbose=False, evaluate_test=False
    )
    item_result = trainmod.train_model(
        "item", epochs=epochs, config=config, verbose=False, evaluate_test=False
    )
    family_emb = _embeddings(family_result["model"], family_result["vocab"], test, config.max_len)
    item_emb = _embeddings(item_result["model"], item_result["vocab"], test, config.max_len)
    return {
        "test_queries": len(test),
        "seen_queries": len(seen_indices),
        "family_all": evalm.metrics_for_queries(family_emb, test, range(len(test))),
        "item_all": evalm.metrics_for_queries(item_emb, test, range(len(test))),
        "family_seen": evalm.metrics_for_queries(family_emb, test, seen_indices),
        "item_seen": evalm.metrics_for_queries(item_emb, test, seen_indices),
    }
