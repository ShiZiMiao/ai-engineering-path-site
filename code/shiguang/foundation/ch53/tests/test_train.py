from __future__ import annotations

import random

import data
import train


def test_batches_use_unique_anchors() -> None:
    listings, _ = data.make_dataset()
    pairs = data.positive_pairs(listings[:240])
    batches = train.make_batches(pairs, 32, random.Random(1703))
    for batch in batches:
        anchors = [anchor.listing_id for anchor, _ in batch]
        assert len(anchors) == len(set(anchors))
        assert len(batch) <= 32


def test_one_epoch_training_is_finite() -> None:
    config = train.TrainConfig(epochs=1, hard_negatives=False, patience=1)
    result = train.train_model("family", epochs=1, config=config, verbose=False, evaluate_test=True)
    assert len(result["history"]) == 1
    assert 0.0 <= float(result["test"]["recall@1"]) <= 1.0
    assert 0.0 <= float(result["test"]["recall@5"]) <= 1.0
    assert 0.0 <= float(result["test"]["mrr"]) <= 1.0
